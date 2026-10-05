#!/usr/bin/env python3
"""ASCENT's Qwen2.5-7B-Instruct server (model_api/qwen25_out.py), unchanged except that the model is loaded 4-bit NF4 with
bitsandbytes (double quantisation, bf16 compute) so it fits next to the benchmark's shared perception servers on one 24 GB GPU:
5.4 GB peak instead of ~15 GB; ~2 s per frontier decision (gate test 2026-10-06). Greedy decoding as in ASCENT (do_sample=False).
Run from the ASCENT clone in ~/venvs/ascent:  python <this file> --port 13181"""
import argparse, os, sys
sys.path.insert(0, os.getcwd())
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from model_api.qwen25_out import QWen2_5, set_seed
from model_api.server_wrapper_out import ServerMixin, host_model


class QWen2_5_4bit(QWen2_5):
    def __init__(self, model_name="pretrained_weights/Qwen2.5-7b", device="cuda:0", seed=2025):
        set_seed(seed); self.device = device
        q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)
        self.model = AutoModelForCausalLM.from_pretrained(model_name, quantization_config=q, device_map={"": device}, torch_dtype=torch.bfloat16).eval()
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.generation_config = dict(max_new_tokens=512, do_sample=False, temperature=None, top_p=None, top_k=None)
        print(f"Qwen2.5-7B-Instruct 4-bit loaded: {torch.cuda.memory_allocated() / 2**30:.2f} GB", flush=True)


class Server(ServerMixin, QWen2_5_4bit):
    def process_payload(self, payload):
        if payload is None:
            return {"status": "ok", "message": "Qwen25 service is running"}
        return {"response": self.chat(payload["txt"])}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=13181); a = ap.parse_args()
    host_model(Server(), name="qwen2_5", port=a.port)
