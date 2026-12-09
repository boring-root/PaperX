import re

log_file = "/home/stupid-bull/.gemini/antigravity/brain/4573f3b9-5caa-44bb-a8d2-e24818a69927/.system_generated/logs/overview.txt"
with open(log_file, "r") as f:
    content = f.read()

# Find the block starting with "1: {% extends 'base.html' %}"
start_idx = content.find("1: {% extends 'base.html' %}")
if start_idx != -1:
    end_idx = content.find("254: {% endblock %}", start_idx)
    if end_idx != -1:
        block = content[start_idx:end_idx + len("254: {% endblock %}")]
        lines = block.split("\n")
        cleaned_lines = []
        for line in lines:
            # Remove the line number prefix e.g. "1: "
            cleaned_line = re.sub(r'^\d+:\s', '', line)
            cleaned_lines.append(cleaned_line)
        
        with open("/home/stupid-bull/PaperX/templates/registration/login.html", "w") as out:
            out.write("\n".join(cleaned_lines))
        print("Restored login.html!")
    else:
        print("End not found")
else:
    print("Start not found")
