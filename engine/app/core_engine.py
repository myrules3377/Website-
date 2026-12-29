"""Offline deterministic multi-file starter generator. Not a trained AI model."""
from __future__ import annotations
import re

LANGUAGES = {
    "python": (".py", "Python"), "javascript": (".js", "JavaScript"),
    "typescript": (".ts", "TypeScript"), "html": (".html", "HTML"),
    "css": (".css", "CSS"), "java": (".java", "Java"),
    "kotlin": (".kt", "Kotlin"), "c": (".c", "C"), "cpp": (".cpp", "C++"),
    "dart": (".dart", "Dart"), "sql": (".sql", "SQL"), "php": (".php", "PHP"),
}

def list_languages():
    return [{"id": key, "name": value[1], "extension": value[0]} for key, value in LANGUAGES.items()]

def _clean(value, limit=500):
    return " ".join(str(value).replace("\\", " ").replace("\r", " ").replace("\n", " ").split())[:limit]

def generate_starter(language, project_name, prompt):
    key = language.strip().lower()
    if key not in LANGUAGES:
        raise ValueError("Unsupported language: " + key)
    name, request = _clean(project_name, 80) or "New Project", _clean(prompt)
    ext = LANGUAGES[key][0]
    templates = {
        "python": '"""Project: {name} | Request: {request}"""\n\ndef main():\n    print("Hello from {name}")\n\nif __name__ == "__main__":\n    main()\n',
        "javascript": '// Project: {name}\nconsole.log("Hello from {name}");\n',
        "typescript": '// Project: {name}\nconsole.log("Hello from {name}");\n',
        "html": '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{name}</title></head><body><h1>{name}</h1><p>{request}</p></body></html>\n',
        "css": "body { margin: 0; font-family: system-ui, sans-serif; }\n",
        "java": 'public class Main { public static void main(String[] args) { System.out.println("Hello from {name}"); } }\n',
        "kotlin": 'fun main() { println("Hello from {name}") }\n',
        "c": '#include <stdio.h>\nint main(void) { puts("Hello from {name}"); return 0; }\n',
        "cpp": '#include <iostream>\nint main() { std::cout << "Hello from {name}"; return 0; }\n',
        "dart": 'void main() { print("Hello from {name}"); }\n',
        "sql": 'CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY, title TEXT NOT NULL);\n',
        "php": '<?php\ndeclare(strict_types=1);\necho "Hello from {name}";\n',
    }
    filename = "Main.java" if key == "java" else ("index" + ext if key in ("html", "css") else "main" + ext)
    return {"language": key, "language_name": LANGUAGES[key][1], "path": filename,
            "content": templates[key].replace("{name}", name).replace("{request}", request),
            "engine": "offline-template-v2", "quality_note": "Deterministic starter, not intelligent AI."}

def generate_project(target, project_name, prompt):
    target = target.strip().lower()
    name, request = _clean(project_name, 80) or "New Project", _clean(prompt)
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "project"
    if target == "web":
        files = [
            {"path":"index.html","content":'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+name+'</title><link rel="stylesheet" href="style.css"></head><body><main class="card"><p>PROJECT STARTER</p><h1>'+name+'</h1><p>'+request+'</p><button id="action">Try it</button><p id="result" aria-live="polite"></p></main><script src="app.js"></script></body></html>\n'},
            {"path":"style.css","content":":root{font-family:system-ui,sans-serif;color:#172033;background:#eef2f8}body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px}.card{width:min(100%,620px);padding:40px;border-radius:24px;background:white;box-shadow:0 20px 60px #1c2b4618}button{border:0;border-radius:12px;padding:12px 20px;background:#172033;color:white;font:inherit;cursor:pointer}"},
            {"path":"app.js","content":"const button=document.querySelector('#action');\nconst result=document.querySelector('#result');\nbutton?.addEventListener('click',()=>{if(result)result.textContent='Your project is running locally.';});\n"},
            {"path":"README.md","content":"# "+name+"\n\n"+request+"\n\n## Run\nOpen index.html in a modern browser. No install or internet connection is required.\n\nThis is an offline starter scaffold, not a full AI implementation.\n"}
        ]
    elif target == "fullstack":
        files = [
            {"path":"frontend/index.html","content":'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+name+'</title><link rel="stylesheet" href="style.css"></head><body><main><h1>'+name+'</h1><p>'+request+'</p><button id="load">Check backend</button><pre id="result">Ready</pre></main><script src="app.js"></script></body></html>\n'},
            {"path":"frontend/style.css","content":"body{font-family:system-ui,sans-serif;margin:0;padding:32px;background:#f1f5f9;color:#172033}main{max-width:720px;margin:auto;background:white;padding:32px;border-radius:20px}button{padding:10px 16px;border:0;border-radius:10px;background:#172033;color:white}pre{white-space:pre-wrap}"},
            {"path":"frontend/app.js","content":"const button=document.querySelector('#load');\nconst result=document.querySelector('#result');\nbutton?.addEventListener('click',async()=>{try{const response=await fetch('http://127.0.0.1:8000/api/status');if(!response.ok)throw new Error('Backend returned '+response.status);const data=await response.json();if(result)result.textContent=JSON.stringify(data,null,2);}catch(error){if(result)result.textContent='Backend unavailable. Start the FastAPI server first.';}});\n"},
            {"path":"backend/main.py","content":'from fastapi import FastAPI\nfrom fastapi.middleware.cors import CORSMiddleware\n\napp = FastAPI(title="'+name+' API", version="1.0.0")\napp.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"], allow_methods=["GET"], allow_headers=["*"])\n\n@app.get("/api/status")\ndef status():\n    return {"status": "ok", "project": "'+name+'"}\n'},
            {"path":"backend/requirements.txt","content":"fastapi>=0.115,<1.0\nuvicorn[standard]>=0.34,<1.0\n"},
            {"path":"README.md","content":"# "+name+"\n\n"+request+"\n\n## Run locally\n\n1. Backend: change to backend, create a virtual environment, install requirements, then run uvicorn main:app --reload --host 127.0.0.1 --port 8000.\n2. Frontend: in another terminal change to frontend and run python -m http.server 5500 --bind 127.0.0.1.\n3. Open http://127.0.0.1:5500.\n\nThis is a runnable frontend/API starter. Add real domain logic, persistence, authentication, and tests before production use.\n"}
        ]
    elif target == "desktop":
        files = [
            {"path":"main.py","content":'import tkinter as tk\nfrom tkinter import ttk\n\nclass App(tk.Tk):\n    def __init__(self):\n        super().__init__()\n        self.title("'+name+'")\n        self.geometry("720x480")\n        ttk.Label(self, text="'+name+'", font=("Arial", 22, "bold")).pack(pady=24)\n        ttk.Label(self, text="'+request+'", wraplength=620).pack(padx=24, pady=12)\n        ttk.Button(self, text="Get started", command=self.show_message).pack(pady=12)\n    def show_message(self):\n        ttk.Label(self, text="Your desktop app is running.").pack(pady=8)\n\nif __name__ == "__main__":\n    App().mainloop()\n'},
            {"path":"README.md","content":"# "+name+"\n\n"+request+"\n\n## Run\nRequires Python 3.10+ with Tk support. Run python main.py.\n\nThis is a desktop GUI starter. Extend it with your application's actual features.\n"},
            {"path":"requirements.txt","content":"# Uses Python standard library tkinter; no pip packages required.\n"}
        ]
    elif target == "python":
        files = [
            {"path":"main.py","content":'"""'+name+' - '+request+'"""\n\ndef main():\n    print("Welcome to '+name+'")\n\nif __name__ == "__main__":\n    main()\n'},
            {"path":"README.md","content":"# "+name+"\n\n"+request+"\n\nRequires Python 3.10+. Run with python main.py. Standard library only.\n"},
            {"path":"requirements.txt","content":"# No third-party dependencies required.\n"},
            {"path":".gitignore","content":"__pycache__/\n*.py[cod]\n.venv/\n"}
        ]
    elif target == "android":
        package = "com.example." + slug.replace("-", "")
        files = [
            {"path":"settings.gradle.kts","content":'pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }\ndependencyResolutionManagement { repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS); repositories { google(); mavenCentral() } }\nrootProject.name = "'+slug+'"\ninclude(":app")\n'},
            {"path":"build.gradle.kts","content":'plugins { id("com.android.application") version "8.7.3" apply false; id("org.jetbrains.kotlin.android") version "2.0.21" apply false; id("org.jetbrains.kotlin.plugin.compose") version "2.0.21" apply false }\n'},
            {"path":"gradle.properties","content":"org.gradle.jvmargs=-Xmx2g -Dfile.encoding=UTF-8\nandroid.useAndroidX=true\nkotlin.code.style=official\n"},
            {"path":"app/build.gradle.kts","content":'plugins { id("com.android.application"); id("org.jetbrains.kotlin.android"); id("org.jetbrains.kotlin.plugin.compose") }\nandroid { namespace = "'+package+'"; compileSdk = 35; defaultConfig { applicationId = "'+package+'"; minSdk = 26; targetSdk = 35; versionCode = 1; versionName = "1.0" } }\ndependencies { implementation("androidx.activity:activity-compose:1.9.3"); implementation(platform("androidx.compose:compose-bom:2024.12.01")); implementation("androidx.compose.material3:material3"); implementation("androidx.compose.ui:ui") }\n'},
            {"path":"app/src/main/AndroidManifest.xml","content":'<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application android:theme="@android:style/Theme.Material.Light.NoActionBar" android:label="'+name+'"><activity android:name=".MainActivity" android:exported="true"><intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter></activity></application></manifest>\n'},
            {"path":"app/src/main/java/"+package.replace(".","/")+"/MainActivity.kt","content":'package '+package+'\n\nimport android.os.Bundle\nimport androidx.activity.ComponentActivity\nimport androidx.activity.compose.setContent\nimport androidx.compose.foundation.layout.*\nimport androidx.compose.material3.*\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.unit.dp\n\nclass MainActivity : ComponentActivity() { override fun onCreate(savedInstanceState: Bundle?) { super.onCreate(savedInstanceState); setContent { MaterialTheme { Surface(Modifier.fillMaxSize()) { Column(Modifier.padding(24.dp)) { Text("'+name+'", style=MaterialTheme.typography.headlineMedium); Text("'+request+'") } } } } } }\n'},
            {"path":"README.md","content":"# "+name+"\n\n"+request+"\n\nOpen in Android Studio with JDK 17 and Android SDK 35, sync Gradle, then build. This starter has not been compiled or signed here; verify it in Android Studio.\n"}
        ]
    else:
        raise ValueError("Choose web, fullstack, python, desktop, or android.")
    return {"project_name":name,"target":target,"files":files,"file_count":len(files),
            "total_bytes":sum(len(x["content"].encode("utf-8")) for x in files),
            "engine":"offline-template-v2","summary":"Created a deterministic multi-file starter. Review and test before production use.",
            "saved":False,"notice":"No AI model was used; this is an offline scaffold."}
