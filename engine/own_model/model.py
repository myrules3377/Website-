"""Small decoder-only Transformer initialized from random weights.

Install engine/requirements-training.txt to use this module. No pretrained
weights are loaded by this implementation.
"""

from __future__ import annotations

try:
    import torch
    from torch import nn
except ImportError as exc:  # pragma: no cover - depends on optional training extra
    raise ImportError(
        "PyTorch is required for own-model training. Install engine/requirements-training.txt."
    ) from exc


class CausalSelfAttention(nn.Module):
    def __init__(self, width: int, heads: int, dropout: float) -> None:
        super().__init__()
        if width % heads:
            raise ValueError("width must be divisible by heads")
        self.heads = heads
        self.head_dim = width // heads
        self.qkv = nn.Linear(width, width * 3, bias=False)
        self.output = nn.Linear(width, width, bias=False)
        self.dropout = nn.Dropout(dropout)
        self.resid_dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, steps, width = x.shape
        if steps == 0:
            raise ValueError("Input sequence must contain at least one token")
        q, k, v = self.qkv(x).chunk(3, dim=-1)
        q = q.view(batch, steps, self.heads, self.head_dim).transpose(1, 2)
        k = k.view(batch, steps, self.heads, self.head_dim).transpose(1, 2)
        v = v.view(batch, steps, self.heads, self.head_dim).transpose(1, 2)
        attended = torch.nn.functional.scaled_dot_product_attention(
            q, k, v, dropout_p=self.dropout.p if self.training else 0.0, is_causal=True
        )
        attended = attended.transpose(1, 2).contiguous().view(batch, steps, width)
        return self.resid_dropout(self.output(attended))


class TransformerBlock(nn.Module):
    """Pre-normalized Transformer block with residual connections."""

    def __init__(self, width: int, heads: int, dropout: float) -> None:
        super().__init__()
        self.norm1 = nn.LayerNorm(width)
        self.attention = CausalSelfAttention(width, heads, dropout)
        self.norm2 = nn.LayerNorm(width)
        self.feed_forward = nn.Sequential(
            nn.Linear(width, width * 4),
            nn.GELU(),
            nn.Linear(width * 4, width),
            nn.Dropout(dropout),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.attention(self.norm1(x))
        return x + self.feed_forward(self.norm2(x))


class SmallCausalLM(nn.Module):
    """Configurable small causal LM; this is an architecture, not trained intelligence."""

    def __init__(
        self,
        vocab_size: int = 259,
        context_length: int = 256,
        width: int = 256,
        layers: int = 4,
        heads: int = 4,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        if min(vocab_size, context_length, width, layers, heads) <= 0:
            raise ValueError("Model dimensions must be positive")
        if width % heads:
            raise ValueError("width must be divisible by heads")
        if not 0.0 <= dropout < 1.0:
            raise ValueError("dropout must be in the range [0, 1)")
        self.config = {
            "vocab_size": vocab_size,
            "context_length": context_length,
            "width": width,
            "layers": layers,
            "heads": heads,
            "dropout": dropout,
            "architecture": "small-causal-transformer-v1",
            "normalization": "pre_layer_norm",
            "position_encoding": "learned_absolute",
            "embedding_weights_tied": True,
        }
        self.token_embedding = nn.Embedding(vocab_size, width)
        self.position_embedding = nn.Embedding(context_length, width)
        self.blocks = nn.ModuleList([TransformerBlock(width, heads, dropout) for _ in range(layers)])
        self.final_norm = nn.LayerNorm(width)
        self.lm_head = nn.Linear(width, vocab_size, bias=False)
        self.lm_head.weight = self.token_embedding.weight
        self.apply(self._init_weights)
        # Keep residual branches controlled as depth increases.
        residual_scale = 1.0 / (2 * layers) ** 0.5
        with torch.no_grad():
            for block in self.blocks:
                block.attention.output.weight.mul_(residual_scale)
                block.feed_forward[2].weight.mul_(residual_scale)

    @staticmethod
    def _init_weights(module: nn.Module) -> None:
        if isinstance(module, (nn.Linear, nn.Embedding)):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if isinstance(module, nn.Linear) and module.bias is not None:
                nn.init.zeros_(module.bias)

    def parameter_count(self, *, trainable_only: bool = False) -> int:
        """Return the number of unique parameters (tied embeddings counted once)."""
        parameters = self.parameters()
        return sum(parameter.numel() for parameter in parameters if not trainable_only or parameter.requires_grad)

    def forward(self, input_ids: torch.Tensor, targets: torch.Tensor | None = None):
        if input_ids.ndim != 2:
            raise ValueError("input_ids must have shape [batch, sequence]")
        _, steps = input_ids.shape
        if steps == 0:
            raise ValueError("Input sequence must contain at least one token")
        if steps > self.config["context_length"]:
            raise ValueError("Input exceeds configured context length")
        if input_ids.numel() and (input_ids.min() < 0 or input_ids.max() >= self.config["vocab_size"]):
            raise ValueError("Input token ID is outside the configured vocabulary")
        if targets is not None and targets.shape != input_ids.shape:
            raise ValueError("targets must have the same shape as input_ids")
        positions = torch.arange(steps, device=input_ids.device)
        x = self.token_embedding(input_ids) + self.position_embedding(positions)[None, :, :]
        for block in self.blocks:
            x = block(x)
        logits = self.lm_head(self.final_norm(x))
        loss = None
        if targets is not None:
            if targets.numel() and (targets.min() < 0 or targets.max() >= self.config["vocab_size"]):
                raise ValueError("Target token ID is outside the configured vocabulary")
            loss = nn.functional.cross_entropy(logits.reshape(-1, logits.size(-1)), targets.reshape(-1))
        return logits, loss
