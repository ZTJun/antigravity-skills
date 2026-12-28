#!/usr/bin/env python3
"""
Update skills_index.json by scanning the skills/ directory.
This script extracts descriptions from SKILL.md files and generates the index.
"""
import json
import os
import re

def extract_description(skill_path):
    skill_md_path = os.path.join(skill_path, "SKILL.md")
    if not os.path.exists(skill_md_path):
        return ""
    
    try:
        with open(skill_md_path, "r", encoding="utf-8") as f:
            content = f.read()

            # Restrict parsing to YAML frontmatter when present
            frontmatter = content
            if content.startswith("---"):
                fm_match = re.match(
                    r'^---[ \t]*\r?\n(.*?)^---[ \t]*$',
                    content,
                    re.MULTILINE | re.DOTALL,
                )
                if fm_match:
                    frontmatter = fm_match.group(1)

            # Try to find description in YAML frontmatter
            match = re.search(r'^([ \t]*)description:[ \t]*(.*?)[ \t]*$', frontmatter, re.MULTILINE)
            if match:
                indent = len(match.group(1))
                desc = match.group(2).strip()
                following_lines = frontmatter[match.end():].splitlines()[1:]
                # Block scalar (| or >): read following indented lines
                if re.fullmatch(r'[|>][+-]?', desc):
                    block = []
                    for line in following_lines:
                        if line.strip() and len(line) - len(line.lstrip()) <= indent:
                            break
                        if line.strip():
                            block.append(line.strip())
                    return re.sub(r'\s+', ' ', ' '.join(block)).strip()
                # Plain scalar: join continuation lines indented deeper than the key
                parts = [desc] if desc else []
                for line in following_lines:
                    if line.strip():
                        if len(line) - len(line.lstrip()) <= indent:
                            break
                        parts.append(line.strip())
                desc = ' '.join(parts)
                # Remove quotes if present
                if (desc.startswith('"') and desc.endswith('"')) or (desc.startswith("'") and desc.endswith("'")):
                    desc = desc[1:-1].strip()
                return desc
    except OSError as e:
        raise RuntimeError(f"Error reading {skill_md_path}: {e}") from e
        
    return ""

def build_index():
    skills_dir = "skills"
    
    skills = []
    
    for item in os.listdir(skills_dir):
        item_path = os.path.join(skills_dir, item)
        if os.path.isdir(item_path):
            # Skip hidden directories
            if item.startswith('.'):
                continue
                
            skill_md = os.path.join(item_path, "SKILL.md")
            desc = extract_description(item_path)
            if not desc:
                raise ValueError(f"Missing skill entry or description: {skill_md}")
            skills.append({
                "id": item,
                "path": f"skills/{item}",
                "name": item,
                "description": desc
            })
                
    # Sort by id for consistency
    skills.sort(key=lambda x: x["id"])
    
    if not skills:
        raise ValueError("Refusing to publish an empty skill index")
    return skills


def update_index():
    skills = build_index()
    index_path = "skills_index.json"
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(skills, f, indent=2, ensure_ascii=False)
    print(f"Successfully updated {index_path} with {len(skills)} skills.")

if __name__ == "__main__":
    # Change working directory to project root if run from elsewhere
    # Assuming script is in scripts/ directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    os.chdir(project_root)
    
    update_index()
