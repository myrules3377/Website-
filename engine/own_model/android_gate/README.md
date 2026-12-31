# Android offline inference acceptance gate

A GitHub Linux CPU run is not an Android benchmark. The gate remains pending until the selected checkpoint runs locally with Wi-Fi/mobile data disabled.

Record device model, Android API, ABI, RAM class, checkpoint/tokenizer hashes, model size, quantization and runtime version. Measure cold/warm load, prefill, time-to-first-token, decode tokens/sec at 32/128/512-token prompts, peak PSS/RSS, Java/native heap, battery delta and thermal state over 10 minutes. Run 100 fixed prompts across English, Urdu script, Roman Urdu and code. Record crashes/ANRs, quantized answer parity and network-call count.

Initial gates:
- Cold load <= 15 seconds
- Added peak memory <= 700 MiB
- TTFT <= 8 seconds at 128-token prompt
- Decode >= 2 tokens/sec
- Quantized parity >= 95%
- Zero crash/ANR, severe thermal event or inference network call

These are provisional targets; do not fill results with estimates. A low-RAM phone may need a smaller model, memory-mapped weights, shorter context, INT4 or native runtime.

Evidence JSON must include device, Android API, ABI, checkpoint/tokenizer SHA-256, quantization, airplane_mode=true, network_calls=0, latency_ms, tokens/sec, peak memory, thermal duration/events and fixed-eval cases/parity/crashes/ANRs.

Runtime status: Studio currently talks to a local Python engine endpoint. The browser app does not itself contain a standalone Android inference runtime or bundled checkpoint. Android offline deployment requires mobile runtime integration, model packaging, tokenizer parity, local storage and on-device testing.
