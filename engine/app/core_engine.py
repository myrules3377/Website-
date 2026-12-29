"""Small offline-first language pack engine.

This is a deterministic starter/scaffolding engine, not a trained reasoning model.
It needs only the Python standard library and keeps language-specific templates
behind one small registry.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LanguagePack:
    key: str
    label: str
    extension: str
    template: str
    description: str


def _safe_comment(value: str, limit: int = 500) -> str:
    return " ".join(value.replace("\\", " ").replace("\r", " ").replace("\n", " ").split())[:limit]


PACKS: dict[str, LanguagePack] = {
    "python": LanguagePack("python", "Python", ".py", '"""Project: {name}\nRequest: {request}\n"""\n\ndef main() -> None:\n    print("Hello from {name}")\n\n\nif __name__ == "__main__":\n    main()\n', "Python application starter"),
    "javascript": LanguagePack("javascript", "JavaScript", ".js", '// Project: {name}\n// Request: {request}\n\nfunction main() {{\n  console.log("Hello from {name}");\n}}\n\nmain();\n', "JavaScript starter"),
    "typescript": LanguagePack("typescript", "TypeScript", ".ts", '// Project: {name}\n// Request: {request}\n\nfunction main(): void {{\n  console.log("Hello from {name}");\n}}\n\nmain();\n', "TypeScript starter"),
    "html": LanguagePack("html", "HTML", ".html", '<!doctype html>\n<html lang="en">\n<head>\n  <meta charset="utf-8">\n  <meta name="viewport" content="width=device-width, initial-scale=1">\n  <title>{name}</title>\n</head>\n<body>\n  <main><h1>{name}</h1><p>{request}</p></main>\n</body>\n</html>\n', "HTML page starter"),
    "css": LanguagePack("css", "CSS", ".css", '/* Project: {name} | Request: {request} */\n:root {{ color-scheme: light dark; font-family: system-ui, sans-serif; }}\nbody {{ margin: 0; min-height: 100vh; display: grid; place-items: center; }}\nmain {{ width: min(92vw, 48rem); padding: 2rem; }}\n', "CSS stylesheet starter"),
    "java": LanguagePack("java", "Java", ".java", '// Project: {name}\n// Request: {request}\npublic class Main {{\n    public static void main(String[] args) {{\n        System.out.println("Hello from {name}");\n    }}\n}}\n', "Java application starter"),
    "kotlin": LanguagePack("kotlin", "Kotlin", ".kt", '// Project: {name}\n// Request: {request}\nfun main() {{\n    println("Hello from {name}")\n}}\n', "Kotlin application starter"),
    "c": LanguagePack("c", "C", ".c", '/* Project: {name} | Request: {request} */\n#include <stdio.h>\n\nint main(void) {{\n    puts("Hello from {name}");\n    return 0;\n}}\n', "C program starter"),
    "cpp": LanguagePack("cpp", "C++", ".cpp", '// Project: {name}\n// Request: {request}\n#include <iostream>\n\nint main() {{\n    std::cout << "Hello from {name}\\n";\n    return 0;\n}}\n', "C++ program starter"),
    "dart": LanguagePack("dart", "Dart", ".dart", '// Project: {name}\n// Request: {request}\nvoid main() {{\n  print("Hello from {name}");\n}}\n', "Dart application starter"),
    "sql": LanguagePack("sql", "SQL", ".sql", '-- Project: {name}\n-- Request: {request}\nCREATE TABLE IF NOT EXISTS items (\n    id INTEGER PRIMARY KEY,\n    title VARCHAR(200) NOT NULL,\n    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP\n);\n\nSELECT id, title, created_at FROM items;\n', "SQL schema starter"),
    "php": LanguagePack("php", "PHP", ".php", '<?php\n// Project: {name}\n// Request: {request}\ndeclare(strict_types=1);\n\necho "Hello from {name}";\n', "PHP application starter"),
}


def list_languages() -> list[dict[str, str]]:
    return [
        {"id": pack.key, "name": pack.label, "extension": pack.extension, "description": pack.description}
        for pack in PACKS.values()
    ]


def generate_starter(language: str, project_name: str, prompt: str) -> dict[str, str]:
    key = language.strip().lower()
    if key not in PACKS:
        raise ValueError(f"Unsupported language '{language}'. Choose one of: {', '.join(PACKS)}.")
    pack = PACKS[key]
    name = _safe_comment(project_name, 80) or "New Project"
    request = _safe_comment(prompt)
    # Escape braces in user text before formatting a template.
    content = pack.template.format(name=name.replace("{", "{{").replace("}", "}}"), request=request.replace("{", "{{").replace("}", "}}"))
    filename = "index" + pack.extension if key in {"html", "css"} else ("Main.java" if key == "java" else ("main" + pack.extension))
    return {
        "language": pack.key,
        "language_name": pack.label,
        "path": filename,
        "content": content,
        "engine": "offline-template-v1",
        "quality_note": "This is a starter scaffold generated from a language pack. It does not interpret complex requirements or replace a trained coding model.",
    }
