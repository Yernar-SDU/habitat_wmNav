#!/usr/bin/env python3
"""SMOKE TESTS ONLY (GPU full while the Gazebo queues run): ASCENT's own Qwen2.5-7B-Instruct server (model_api/qwen25_out.py,
bf16 = ASCENT's precision, greedy, same system prompt and chat template) on the CPU. Its chat() is ASCENT's except for the
`torch.cuda.synchronize` call, which fails on a CPU device. The full native runs use agents/ascent/qwen_server.py (4-bit NF4 on
the GPU), as the H-ROS and Gazebo ASCENT runs did.
Run from the ASCENT clone in ~/venvs/ascent with CUDA_VISIBLE_DEVICES= :  python <this file> --port 13181 [--threads 8]"""
import argparse, os, sys
sys.path.insert(0, os.getcwd())
import torch
from model_api.qwen25_out import QWen2_5
from model_api.server_wrapper_out import ServerMixin, host_model


class QWen2_5_CPU(QWen2_5):
    def __init__(self):
        super().__init__(device="cpu")

    def chat(self, txt: str) -> str:   # QWen2_5.chat without torch.cuda.synchronize
        messages = [
            {"role": "system", "content": "You are an AI assistant with advanced spatial reasoning capabilities. Your task is to choose the optimal option to find the target object."},
            {"role": "user", "content": txt},
        ]
        text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        model_inputs = self.tokenizer([text], return_tensors="pt").to(self.device)
        generated_ids = self.model.generate(**model_inputs, **self.generation_config)
        output_ids = generated_ids[0][len(model_inputs.input_ids[0]):]
        return self.tokenizer.decode(output_ids, skip_special_tokens=True)


class Server(ServerMixin, QWen2_5_CPU):
    def process_payload(self, payload):
        if payload is None:
            return {"status": "ok", "message": "Qwen25 service is running"}
        return {"response": self.chat(payload["txt"])}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=13181); ap.add_argument("--threads", type=int, default=8)
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    host_model(Server(), name="qwen2_5", port=a.port)
