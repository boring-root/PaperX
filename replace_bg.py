import re

with open("/home/stupid-bull/PaperX/templates/registration/register.html", "r") as f:
    content = f.read()

# Replace the giant base64 image with the static AI generated one
new_content = re.sub(
    r"background-image:\s*url\('data:image/png;base64,[^']+'\);",
    "background-image: linear-gradient(to bottom, rgba(8, 12, 10, 0.7), rgba(8, 12, 10, 0.95)), url('/static/images/bull_bear_bg.png');",
    content
)

with open("/home/stupid-bull/PaperX/templates/registration/register.html", "w") as f:
    f.write(new_content)
