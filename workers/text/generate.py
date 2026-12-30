"""Trusted one-request local MLX worker; model output is returned only as text."""

import contextlib
import json
import sys
import time


def main():
    request = json.load(sys.stdin)
    with contextlib.redirect_stdout(sys.stderr):
        import mlx.core as mx
        from mlx_lm import load, stream_generate
        from mlx_lm.sample_utils import make_sampler

        mx.random.seed(request.get("seed", 42))
        mx.set_memory_limit(30 * 1024**3)
        mx.set_cache_limit(4 * 1024**3)
        started = time.monotonic()
        model, tokenizer = load(request["model_path"], tokenizer_config={"trust_remote_code": False})
        loaded = time.monotonic()
        prompt = tokenizer.apply_chat_template(request["messages"], tokenize=False, add_generation_prompt=True, enable_thinking=False)
        tokens = tokenizer.encode(prompt)
        if len(tokens) > 8192:
            raise ValueError("Input token budget exceeded")
        text = ""
        last = None
        processors = []
        if request.get("schema"):
            import numpy as np
            from llguidance import LLMatcher
            from llguidance.hf import from_tokenizer

            ll_tokenizer = from_tokenizer(tokenizer._tokenizer, n_vocab=model.args.vocab_size, eos_token=list(tokenizer.eos_token_ids))
            grammar = LLMatcher.grammar_from_json_schema(request["schema"])
            matcher = LLMatcher(ll_tokenizer, grammar, log_level=0)
            if matcher.is_error():
                raise ValueError(matcher.get_error())
            seen = [None]

            def mask_tokens(input_tokens, logits):
                count = len(input_tokens)
                if seen[0] is not None:
                    new_tokens = input_tokens[seen[0]:].tolist()
                    if new_tokens and all(t in tokenizer.eos_token_ids for t in new_tokens) and (matcher.is_accepting() or matcher.is_stopped()):
                        # MLX precomputes one step ahead, including an EOS step.
                        allowed = mx.array([i in tokenizer.eos_token_ids for i in range(logits.shape[-1])])
                        return mx.where(allowed, logits, -float("inf"))
                    if not matcher.consume_tokens(new_tokens):
                        raise ValueError(f"Schema decoder rejected generated token(s) {new_tokens}, text={tokenizer.decode(new_tokens)!r}, lengths={seen[0]}->{count}, error={matcher.get_error()}")
                seen[0] = count
                bias = np.frombuffer(matcher.compute_logit_bias(), dtype=np.uint8)
                if matcher.is_error():
                    raise ValueError(matcher.get_error())
                allowed = mx.array(bias[:logits.shape[-1]] != 0)
                return mx.where(allowed, logits, -float("inf"))

            processors.append(mask_tokens)
        for response in stream_generate(model, tokenizer, prompt=prompt, max_tokens=request.get("max_tokens", 2048), sampler=make_sampler(temp=request.get("temperature", 0.4), top_p=0.9, top_k=20), logits_processors=processors):
            text += response.text
            last = response
        stats = {"load_s": loaded - started, "elapsed_s": time.monotonic() - started, "prompt_tokens": last.prompt_tokens if last else len(tokens), "output_tokens": last.generation_tokens if last else 0, "generation_tps": last.generation_tps if last else 0, "peak_memory_gb": last.peak_memory if last else 0, "finish_reason": last.finish_reason if last else "empty", "metal": mx.metal.is_available(), "constrained_json": bool(processors)}
    print(json.dumps({"text": text, "stats": stats}))


if __name__ == "__main__":
    main()
