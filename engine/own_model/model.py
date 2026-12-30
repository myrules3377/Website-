"""Versioned decoder-only Transformer with RoPE and optional inference KV cache.

V1 learned-absolute and V2 RoPE checkpoints remain loadable. New models default
to V3 RoPE + GQA + RMSNorm + SwiGLU, with a compact key/value cache.
"""
from __future__ import annotations

import math

try:
    import torch
    from torch import nn
except ImportError as exc:  # pragma: no cover
    raise ImportError("PyTorch is required for own-model training. Install engine/requirements-training.txt.") from exc


def _apply_rope(x: torch.Tensor, positions: torch.Tensor) -> torch.Tensor:
    """Apply rotary position embeddings to [batch, heads, steps, head_dim]."""
    head_dim = x.shape[-1]
    if head_dim % 2:
        raise ValueError("RoPE requires an even attention head dimension")
    inv_freq = 1.0 / (10000 ** (torch.arange(0, head_dim, 2, device=x.device, dtype=torch.float32) / head_dim))
    angles = positions.to(torch.float32)[:, None] * inv_freq[None, :]
    cos = angles.cos().to(dtype=x.dtype)[None, None, :, :]
    sin = angles.sin().to(dtype=x.dtype)[None, None, :, :]
    paired = x.reshape(*x.shape[:-1], head_dim // 2, 2)
    first, second = paired[..., 0], paired[..., 1]
    rotated = torch.stack((first * cos - second * sin, first * sin + second * cos), dim=-1)
    return rotated.flatten(-2)




class RMSNorm(nn.Module):
    """Root-mean-square normalization without mean subtraction."""
    def __init__(self, width: int, eps: float = 1e-6) -> None:
        super().__init__()
        self.weight = nn.Parameter(torch.ones(width))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        scale = torch.rsqrt(x.float().pow(2).mean(dim=-1, keepdim=True) + self.eps)
        return (x * scale.to(dtype=x.dtype)) * self.weight.to(dtype=x.dtype)


class SwiGLU(nn.Module):
    """Gated feed-forward block used by modern decoder-only Transformers."""
    def __init__(self, width: int, dropout: float) -> None:
        super().__init__()
        hidden = math.ceil((8 * width / 3) / 8) * 8
        self.gate_proj = nn.Linear(width, hidden, bias=False)
        self.up_proj = nn.Linear(width, hidden, bias=False)
        self.down_proj = nn.Linear(hidden, width, bias=False)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.dropout(self.down_proj(torch.nn.functional.silu(self.gate_proj(x)) * self.up_proj(x)))

class CausalSelfAttention(nn.Module):
    def __init__(self, width: int, heads: int, dropout: float, position_encoding: str,
                 kv_heads: int | None = None) -> None:
        super().__init__()
        if width % heads:
            raise ValueError("width must be divisible by heads")
        self.heads = heads
        self.kv_heads = heads if kv_heads is None else kv_heads
        if self.kv_heads <= 0 or heads % self.kv_heads:
            raise ValueError("kv_heads must be a positive divisor of attention heads")
        self.head_dim = width // heads
        if position_encoding == "rope" and self.head_dim % 2:
            raise ValueError("RoPE requires width / heads to be even")
        self.position_encoding = position_encoding
        q_width = heads * self.head_dim
        kv_width = self.kv_heads * self.head_dim
        self.qkv = nn.Linear(width, q_width + 2 * kv_width, bias=False)
        self.output = nn.Linear(width, width, bias=False)
        self.dropout = nn.Dropout(dropout)
        self.resid_dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor, past_key_value=None, *, use_cache: bool = False):
        batch, steps, width = x.shape
        if steps == 0:
            raise ValueError("Input sequence must contain at least one token")
        q_width = self.heads * self.head_dim
        kv_width = self.kv_heads * self.head_dim
        q, k, v = torch.split(self.qkv(x), [q_width, kv_width, kv_width], dim=-1)
        q = q.view(batch, steps, self.heads, self.head_dim).transpose(1, 2)
        k = k.view(batch, steps, self.kv_heads, self.head_dim).transpose(1, 2)
        v = v.view(batch, steps, self.kv_heads, self.head_dim).transpose(1, 2)
        past_length = 0
        if past_key_value is not None:
            past_k, past_v = past_key_value
            if (past_k.shape[:2] != k.shape[:2] or past_v.shape != past_k.shape
                    or past_k.shape[3] != k.shape[3]):
                raise ValueError("Cached key/value shape does not match current input")
            past_length = past_k.shape[2]
        if self.position_encoding == "rope":
            positions = torch.arange(past_length, past_length + steps, device=x.device)
            q = _apply_rope(q, positions)
            k = _apply_rope(k, positions)
        if past_key_value is not None:
            k = torch.cat((past_k, k), dim=2)
            v = torch.cat((past_v, v), dim=2)
        if past_key_value is None:
            attention_mask = None
            causal = True
        else:
            query_positions = past_length + torch.arange(steps, device=x.device)
            key_positions = torch.arange(k.shape[2], device=x.device)
            attention_mask = key_positions[None, :] <= query_positions[:, None]
            causal = False
        attention_args = {
            "attn_mask": attention_mask,
            "dropout_p": self.dropout.p if self.training else 0.0,
            "is_causal": causal,
        }
        if self.kv_heads == self.heads:
            attended = torch.nn.functional.scaled_dot_product_attention(q, k, v, **attention_args)
        else:
            # Prefer native SDPA GQA to avoid explicitly materializing repeated
            # K/V heads. Older supported PyTorch releases do not expose
            # enable_gqa, so retain a numerically equivalent compatibility path.
            try:
                attended = torch.nn.functional.scaled_dot_product_attention(
                    q, k, v, enable_gqa=True, **attention_args
                )
            except TypeError:
                repeat = self.heads // self.kv_heads
                attended = torch.nn.functional.scaled_dot_product_attention(
                    q, k.repeat_interleave(repeat, dim=1),
                    v.repeat_interleave(repeat, dim=1), **attention_args
                )
        attended = attended.transpose(1, 2).contiguous().view(batch, steps, width)
        return self.resid_dropout(self.output(attended)), ((k, v) if use_cache else None)


class TransformerBlock(nn.Module):
    """Pre-normalized Transformer block with residual connections."""
    def __init__(self, width: int, heads: int, dropout: float, position_encoding: str,
                 kv_heads: int, normalization: str, feed_forward_type: str) -> None:
        super().__init__()
        norm_factory = RMSNorm if normalization == "rms_norm" else nn.LayerNorm
        self.norm1 = norm_factory(width)
        self.attention = CausalSelfAttention(width, heads, dropout, position_encoding, kv_heads)
        self.norm2 = norm_factory(width)
        if feed_forward_type == "swiglu":
            self.feed_forward = SwiGLU(width, dropout)
        else:
            self.feed_forward = nn.Sequential(
                nn.Linear(width, width * 4), nn.GELU(), nn.Linear(width * 4, width), nn.Dropout(dropout)
            )

    def forward(self, x: torch.Tensor, past_key_value=None, *, use_cache: bool = False):
        attended, present = self.attention(self.norm1(x), past_key_value, use_cache=use_cache)
        x = x + attended
        return x + self.feed_forward(self.norm2(x)), present


class SmallCausalLM(nn.Module):
    """Configurable causal LM; architecture alone is not trained intelligence."""
    def __init__(
        self, vocab_size: int = 259, context_length: int = 1024, width: int = 256,
        layers: int = 4, heads: int = 4, dropout: float = 0.1,
        position_encoding: str = "rope",
        kv_heads: int | None = None,
        normalization: str = "rms_norm",
        feed_forward_type: str = "swiglu",
    ) -> None:
        super().__init__()
        if min(vocab_size, context_length, width, layers, heads) <= 0:
            raise ValueError("Model dimensions must be positive")
        if width % heads:
            raise ValueError("width must be divisible by heads")
        if position_encoding not in {"rope", "learned_absolute"}:
            raise ValueError("position_encoding must be rope or learned_absolute")
        if normalization not in {"pre_layer_norm", "rms_norm"}:
            raise ValueError("normalization must be pre_layer_norm or rms_norm")
        if feed_forward_type not in {"gelu", "swiglu"}:
            raise ValueError("feed_forward_type must be gelu or swiglu")
        kv_heads = max(1, heads // 2) if kv_heads is None else kv_heads
        if kv_heads <= 0 or heads % kv_heads:
            raise ValueError("kv_heads must be a positive divisor of heads")
        if position_encoding == "rope" and (width // heads) % 2:
            raise ValueError("RoPE requires width / heads to be even")
        if not 0.0 <= dropout < 1.0:
            raise ValueError("dropout must be in the range [0, 1)")
        advanced_blocks = kv_heads < heads or normalization == "rms_norm" or feed_forward_type == "swiglu"
        architecture = (
            f"small-causal-transformer-v3-{position_encoding}-gqa-rmsnorm-swiglu" if advanced_blocks
            else "small-causal-transformer-v2-rope" if position_encoding == "rope"
            else "small-causal-transformer-v1"
        )
        self.config = {
            "vocab_size": vocab_size, "context_length": context_length, "width": width,
            "layers": layers, "heads": heads, "kv_heads": kv_heads, "dropout": dropout,
            "architecture": architecture,
            "normalization": normalization, "position_encoding": position_encoding,
            "feed_forward_type": feed_forward_type, "embedding_weights_tied": True,
        }
        self.token_embedding = nn.Embedding(vocab_size, width)
        self.position_embedding = nn.Embedding(context_length, width) if position_encoding == "learned_absolute" else None
        self.blocks = nn.ModuleList([
            TransformerBlock(width, heads, dropout, position_encoding, kv_heads,
                             normalization, feed_forward_type) for _ in range(layers)
        ])
        self.final_norm = RMSNorm(width) if normalization == "rms_norm" else nn.LayerNorm(width)
        self.lm_head = nn.Linear(width, vocab_size, bias=False)
        self.lm_head.weight = self.token_embedding.weight
        self.apply(self._init_weights)
        residual_scale = 1.0 / (2 * layers) ** 0.5
        with torch.no_grad():
            for block in self.blocks:
                block.attention.output.weight.mul_(residual_scale)
                if isinstance(block.feed_forward, SwiGLU):
                    block.feed_forward.down_proj.weight.mul_(residual_scale)
                else:
                    block.feed_forward[2].weight.mul_(residual_scale)

    @staticmethod
    def _init_weights(module: nn.Module) -> None:
        if isinstance(module, (nn.Linear, nn.Embedding)):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if isinstance(module, nn.Linear) and module.bias is not None:
                nn.init.zeros_(module.bias)

    def parameter_count(self, *, trainable_only: bool = False) -> int:
        return sum(p.numel() for p in self.parameters() if not trainable_only or p.requires_grad)

    def forward(self, input_ids: torch.Tensor, targets: torch.Tensor | None = None,
                past_key_values=None, *, use_cache: bool = False):
        if input_ids.ndim != 2:
            raise ValueError("input_ids must have shape [batch, sequence]")
        _, steps = input_ids.shape
        if steps == 0:
            raise ValueError("Input sequence must contain at least one token")
        if input_ids.numel() and (input_ids.min() < 0 or input_ids.max() >= self.config["vocab_size"]):
            raise ValueError("Input token ID is outside the configured vocabulary")
        if targets is not None and targets.shape != input_ids.shape:
            raise ValueError("targets must have the same shape as input_ids")
        if past_key_values is not None and len(past_key_values) != len(self.blocks):
            raise ValueError("Cache must contain one key/value pair per Transformer block")
        past_length = 0 if past_key_values is None else past_key_values[0][0].shape[2]
        if past_length + steps > self.config["context_length"]:
            raise ValueError("Input plus cached tokens exceeds configured context length")
        positions = torch.arange(past_length, past_length + steps, device=input_ids.device)
        x = self.token_embedding(input_ids)
        if self.position_embedding is not None:
            x = x + self.position_embedding(positions)[None, :, :]
        presents = []
        for index, block in enumerate(self.blocks):
            past = None if past_key_values is None else past_key_values[index]
            x, present = block(x, past, use_cache=use_cache)
            if use_cache:
                presents.append(present)
        logits = self.lm_head(self.final_norm(x))
        loss = None
        if targets is not None:
            # -100 is PyTorch's explicit ignore_index for completion-only SFT.
            # Validate every real target while permitting masked prompt/pad labels.
            valid_targets = targets[targets != -100]
            if valid_targets.numel() and (
                valid_targets.min() < 0 or valid_targets.max() >= self.config["vocab_size"]
            ):
                raise ValueError("Target token ID is outside the configured vocabulary")
            if not valid_targets.numel():
                raise ValueError("targets must contain at least one non-masked token")
            loss = nn.functional.cross_entropy(
                logits.reshape(-1, logits.size(-1)), targets.reshape(-1),
                ignore_index=-100,
            )
        if use_cache:
            return logits, loss, tuple(presents)
        return logits, loss
