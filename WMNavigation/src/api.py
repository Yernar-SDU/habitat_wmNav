import logging
from openai import OpenAI
import base64
import numpy as np
from PIL import Image
import io
import os

logging.getLogger("openai").setLevel(logging.ERROR)
logging.getLogger("httpx").setLevel(logging.ERROR)



def encode_image(image):
    try:
        # 将numpy数组转换回PIL图像
        image = Image.fromarray(image[:, :, :3], mode='RGB')

        # 将图像保存到字节流中
        buffered = io.BytesIO()
        image.save(buffered, format="PNG")

        # 将字节流编码为Base64
        return base64.b64encode(buffered.getvalue()).decode('utf-8')
    except Exception as e:
        raise RuntimeError(f"Failed to convert image to base64: {e}")


class GeminiVLM:
    """
    A specific implementation of a VLM using the Gemini API for image and text inference.
    """

    def __init__(self, model="gemini-2.0-flash", system_instruction=None, reasoning_effort=None, **kwargs):
        """
        Initialize the Gemini model with specified configuration.

        Parameters
        ----------
        model : str
            The model version to be used.
        system_instruction : str, optional
            System instructions for model behavior.
        """
        self.name = model
        self.client = OpenAI(
            api_key=os.environ.get("GEMINI_API_KEY"),
            base_url=os.environ.get("GEMINI_BASE_URL")
        )

        self.system_instruction = system_instruction

        self.spend = 0
        if '1.5-flash' in self.name:
            self.cost_per_input_token = 0.075 / 1_000_000
            self.cost_per_output_token = 0.3 / 1_000_000
        elif '1.5-pro' in self.name:
            self.cost_per_input_token = 1.25 / 1_000_000
            self.cost_per_output_token = 5 / 1_000_000
        elif '2.5-flash-lite' in self.name or '3.1-flash-lite' in self.name:
            self.cost_per_input_token = 0.1 / 1_000_000
            self.cost_per_output_token = 0.4 / 1_000_000
        elif '2.5-flash' in self.name:
            self.cost_per_input_token = 0.3 / 1_000_000
            self.cost_per_output_token = 2.5 / 1_000_000
        elif '2.5-pro' in self.name:
            self.cost_per_input_token = 1.25 / 1_000_000
            self.cost_per_output_token = 10 / 1_000_000
        else:
            self.cost_per_input_token = 0.1 / 1_000_000
            self.cost_per_output_token = 0.4 / 1_000_000
        # Gemini 2.5 thinks by default and bills thoughts as output tokens; 'none' turns it off on flash models.
        # Passed through the OpenAI-compatible endpoint as reasoning_effort (verify once the API quota is available).
        self._extra = {"reasoning_effort": reasoning_effort} if reasoning_effort else {}

    def call_chat(self, image: list[np.array], text_prompt: str, json_schema: dict = None):
        base64_image = encode_image(image[0])
        try:
            response = self.client.chat.completions.create(
                model=self.name,
                messages=[
                    {
                        "role": "system",
                        "content": self.system_instruction
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": text_prompt},
                            {
                                "type": "image_url",
                                "image_url": f"data:image/png;base64,{base64_image}",
                            },
                        ],
                    }
                ],
                max_tokens=500,
                temperature=0,
                top_p=1,
                stream=False,
                **self._extra
            )
            self.spend += (response.usage.prompt_tokens * self.cost_per_input_token +
                           response.usage.completion_tokens * self.cost_per_output_token)
        except Exception as e:
            print(f"GEMINI API ERROR: {e}")
            return "GEMINI API ERROR"
        return response.choices[0].message.content

    def call(self, image: list[np.array], text_prompt: str, json_schema: dict = None):
        base64_image = encode_image(image[0])
        try:
            response = self.client.chat.completions.create(
                model=self.name,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": text_prompt},
                            {
                                "type": "image_url",
                                "image_url": f"data:image/png;base64,{base64_image}",
                            },
                        ],
                    }
                ],
                max_tokens=500,
                temperature=0,
                top_p=1,
                stream=False,
                **self._extra
            )
            self.spend += (response.usage.prompt_tokens * self.cost_per_input_token +
                           response.usage.completion_tokens * self.cost_per_output_token)
        except Exception as e:
            print(f"GEMINI API ERROR: {e}")
            return "GEMINI API ERROR"
        return response.choices[0].message.content

    def reset(self):
        """
        Reset the context state of the VLM agent.
        """
        pass

    def get_spend(self):
        """
        Retrieve the total spend on model usage.
        """
        return self.spend

class QwenVLM:
    """
    A specific implementation of a VLM using the Qwen API for image and text inference.
    """

    def __init__(self, model="Qwen/Qwen2.5-VL-7B-Instruct", system_instruction=None, guided_json=False):
        """
        Initialize the Qwen model with specified configuration.

        Parameters
        ----------
        model : str
            The model version to be used.
        system_instruction : str, optional
            System instructions for model behavior.
        """
        self.name = model
        self.client = OpenAI(
            api_key=os.environ.get("GEMINI_API_KEY"),
            base_url=os.environ.get("GEMINI_BASE_URL")
        )

        self.system_instruction = system_instruction
        # When True and a json_schema is supplied per call, ask vLLM for schema-constrained decoding
        # (extra_body={"guided_json": schema}); fixes small-model format failures. Off by default.
        self.guided_json = guided_json

        self.spend = 0

    def _extra(self, json_schema):
        if self.guided_json and json_schema is not None:
            return {"extra_body": {"guided_json": json_schema}}
        return {}

    def call_chat(self, image: list[np.array], text_prompt: str, json_schema: dict = None):
        base64_image = encode_image(image[0])
        try:
            response = self.client.chat.completions.create(
                model=self.name,
                messages=[
                    {
                        "role": "system",
                        "content": self.system_instruction
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": text_prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{base64_image}"
                                }
                            },
                        ],
                    }
                ],
                max_tokens=500,
                temperature=0,
                top_p=1,
                stream=False,
                **self._extra(json_schema)
            )
            self.spend += (response.usage.prompt_tokens + response.usage.completion_tokens)

        except Exception as e:
            print(f"GEMINI API ERROR: {e}")
            return "GEMINI API ERROR"
        return response.choices[0].message.content

    def call(self, image: list[np.array], text_prompt: str, json_schema: dict = None):
        base64_image = encode_image(image[0])
        try:
            response = self.client.chat.completions.create(
                model=self.name,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": text_prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{base64_image}"
                                }
                            },
                        ],
                    }
                ],
                max_tokens=500,
                temperature=0,
                top_p=1,
                stream=False,
                **self._extra(json_schema)
            )
            self.spend += (response.usage.prompt_tokens + response.usage.completion_tokens)
        except Exception as e:
            print(f"GEMINI API ERROR: {e}")
            return "GEMINI API ERROR"
        return response.choices[0].message.content

    def reset(self):
        """
        Reset the context state of the VLM agent.
        """
        pass

    def get_spend(self):
        """
        Retrieve the total spend on model usage.
        """
        return self.spend



