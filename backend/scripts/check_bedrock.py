"""Step 6 of the AWS setup: send Bedrock one test message and one test image.

Run from the backend folder, after `aws login`:
    $env:BEDROCK_MODEL_ID = "global.amazon.nova-2-lite-v1:0"
    python scripts/check_bedrock.py

The image is made here and everything on it is made up.
"""

import os
import sys
from io import BytesIO

import boto3
from PIL import Image, ImageDraw, ImageFont


def sample_certificate() -> bytes:
    img = Image.new("RGB", (900, 520), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=30)
    lines = ["SAMPLE - NOT A REAL DOCUMENT", "INCOME CERTIFICATE", "", "Name: Sunita Kumari",
             "Father's name: Ramesh Kumar", "Yearly family income: Rs 1,80,000"]
    for i, line in enumerate(lines):
        draw.text((50, 50 + i * 65), line, fill="black", font=font)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def main() -> int:
    model_id = os.environ.get("BEDROCK_MODEL_ID")
    if not model_id:
        print("Set BEDROCK_MODEL_ID first. See the top of this file.")
        return 1
    client = boto3.client("bedrock-runtime", region_name=os.environ.get("AWS_REGION", "ap-south-1"))

    def ask(content: list) -> str:
        r = client.converse(modelId=model_id, messages=[{"role": "user", "content": content}],
                            inferenceConfig={"maxTokens": 100, "temperature": 0})
        usage = r["usage"]
        text = "".join(b.get("text", "") for b in r["output"]["message"]["content"])
        return f"{text.strip()}   [tokens in {usage['inputTokens']}, out {usage['outputTokens']}]"

    print("Message:", ask([{"text": "Reply with only these words: Bedrock works"}]))
    print("Image:  ", ask([
        {"image": {"format": "png", "source": {"bytes": sample_certificate()}}},
        {"text": "What yearly family income is written here? Reply with the number only."},
    ]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
