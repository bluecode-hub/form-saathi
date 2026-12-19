"""Make the SAMPLE document photos. Every person and number is made up.

    python scripts/make_samples.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent.parent / "samples"
PAGES = {
    "sample-income-certificate": ["INCOME CERTIFICATE", "Name: Sunita Kumari", "Father's name: Shri Ramesh Kumar",
                                  "Yearly family income: Rs 1,80,000/-", "(Rupees one lakh eighty thousand only)", "Date of issue: 10/06/2026"],
    "sample-marksheet": ["CLASS 12 MARKSHEET", "Name: SUNITA KUMARI", "Father's name: RAKESH KUMAR",
                         "Date of birth: 15/08/2005", "Result: PASS"],
    "sample-category-certificate": ["CASTE CERTIFICATE", "Name: Sunita Kumari", "Father's name: Shri Ramesh Kumar",
                                    "Category: Scheduled Caste (SC)", "Date of issue: 05/04/2024"],
    "sample-bpl-card": ["RATION CARD", "Name: Kamla Devi", "Category: Below Poverty Line (BPL)",
                        "Address: SAMPLE House 12, Village Rampur,", "District Sitapur, Uttar Pradesh"],
}


def draw(lines: list[str]) -> Image.Image:
    img = Image.new("RGB", (1100, 760), "#fdfbf4")
    d = ImageDraw.Draw(img)
    d.rectangle((20, 20, 1080, 740), outline="#555555", width=4)
    d.text((60, 50), "SAMPLE - NOT A REAL DOCUMENT", fill="#b00000", font=ImageFont.load_default(size=38))
    for i, line in enumerate(lines):
        d.text((60, 150 + i * 90), line, fill="#111111", font=ImageFont.load_default(size=46 if i == 0 else 36))
    d.text((60, 670), "Made up for testing Form Saathi", fill="#b00000", font=ImageFont.load_default(size=28))
    return img


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, lines in PAGES.items():
        draw(lines).save(OUT / f"{name}.png")
    draw(PAGES["sample-income-certificate"]).filter(ImageFilter.GaussianBlur(16)).save(OUT / "sample-blurry.png")
    print("Saved", len(PAGES) + 1, "images in", OUT)
