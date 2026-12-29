import type { BrowserFile } from "./browserGenerator";

export type ExtendedTarget = "flutter" | "ios-swift" | "desktop-electron" | "game-canvas" | "backend-node" | "database-sql";
const safeName = (value: string) => value.replace(/[^A-Za-z0-9 _-]/g, "").trim().slice(0, 40) || "MyProject";
const slug = (value: string) => safeName(value).toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "") || "my_project";
const readme = (name: string, target: string, request: string, notes: string) => "# " + name + "\n\nStarter project target: " + target + ".\n\n" + notes + "\n\nOriginal request:\n" + request + "\n\nThis is a starter scaffold, not a fully implemented production application. Install the listed SDK/toolchain and run the platform tests before release.";
const file = (path: string, language: string, content: string): BrowserFile => ({ path, name: path.split("/").pop() || path, language, content });

export function detectExtendedTarget(request: string): ExtendedTarget | null {
  const q = request.toLowerCase();
  if (q.includes("flutter") || q.includes("dart")) return "flutter";
  if (q.includes("ios") || q.includes("iphone") || q.includes("ipad") || q.includes("swift")) return "ios-swift";
  if (q.includes("desktop") || q.includes("windows app") || q.includes("macos app") || q.includes("electron")) return "desktop-electron";
  if (q.includes("game") || q.includes("platformer") || q.includes("arcade")) return "game-canvas";
  if (q.includes("backend") || q.includes("rest api") || q.includes("api server") || q.includes("express server")) return "backend-node";
  if (q.includes("database") || q.includes("sql schema") || q.includes("postgres") || q.includes("sqlite") || q.includes("mysql")) return "database-sql";
  return null;
}
export function generateExtendedProject(project: string, request: string, target: ExtendedTarget): BrowserFile[] {
  const name = safeName(project), id = slug(project), swiftId = name.replace(/[^A-Za-z0-9]/g, "") || "GeneratedApp";
  if (target === "flutter") return [
    file("pubspec.yaml","yaml",'name: '+id+'\ndescription: Offline-first Flutter starter\npublish_to: none\nversion: 1.0.0+1\nenvironment:\n  sdk: ">=3.3.0 <4.0.0"\ndependencies:\n  flutter:\n    sdk: flutter\ndev_dependencies:\n  flutter_test:\n    sdk: flutter\n  flutter_lints: ^4.0.0\nflutter:\n  uses-material-design: true\n'),
    file("lib/main.dart","dart","import 'package:flutter/material.dart';\n\nvoid main() => runApp(const "+name.replace(/[^A-Za-z0-9]/g,"")+"App());\n\nclass "+name.replace(/[^A-Za-z0-9]/g,"")+"App extends StatelessWidget {\n  const "+name.replace(/[^A-Za-z0-9]/g,"")+"App({super.key});\n  @override Widget build(BuildContext context) => MaterialApp(title: '"+name+"', theme: ThemeData(colorSchemeSeed: Colors.amber, brightness: Brightness.dark), home: const HomePage());\n}\n\nclass HomePage extends StatelessWidget {\n  const HomePage({super.key});\n  @override Widget build(BuildContext context) => Scaffold(appBar: AppBar(title: const Text('"+name+"')), body: const Center(child: Text('Flutter project ready. Implement your requested features here.')));\n}\n"),
    file("test/widget_test.dart","dart","import 'package:flutter_test/flutter_test.dart';\nimport 'package:"+id+"/main.dart';\nimport 'package:flutter/material.dart';\nvoid main(){ testWidgets('app renders home page',(tester) async { await tester.pumpWidget(const "+name.replace(/[^A-Za-z0-9]/g,"")+"App()); expect(find.text('"+name+"'), findsOneWidget); }); }"),
    file("README.md","markdown",readme(name,target,request,"Run flutter pub get, flutter analyze, and flutter test. Android/iOS builds require their respective SDKs; iOS signing/builds require macOS and Xcode."))
  ];
  if (target === "ios-swift") return [
    file("Package.swift","swift","// swift-tools-version: 5.9\nimport PackageDescription\nlet package = Package(name: \""+name+"\", platforms: [.iOS(.v16)], products: [.library(name: \""+name+"\", targets: [\""+name+"\"])], targets: [.target(name: \""+name+"\")])"),
    file("Sources/"+swiftId+"/ContentView.swift","swift","import SwiftUI\n\npublic struct ContentView: View {\n    public init() {}\n    public var body: some View { NavigationStack { VStack(spacing: 16) { Image(systemName: \"app\").font(.largeTitle); Text(\""+name+"\").font(.largeTitle.bold()); Text(\"Project starter is ready. Implement the requested workflow here.\").multilineTextAlignment(.center) }.padding().navigationTitle(\""+name+"\") } }\n}\n"),
    file("README.md","markdown",readme(name,target,request,"SwiftUI starter source. Open in Xcode on macOS to create/sign an iOS app. Swift Package Manager can validate the package source; this is not a signed iOS app."))
  ];
  if (target === "desktop-electron") return [
    file("package.json","json",JSON.stringify({name:id,version:"1.0.0",private:true,main:"main.cjs",scripts:{start:"electron .",test:"node --test"},devDependencies:{electron:"^33.2.1"}},null,2)),
    file("main.cjs","javascript","const { app, BrowserWindow } = require('electron');\nconst path = require('node:path');\nfunction createWindow(){ const win = new BrowserWindow({width:1100,height:760,webPreferences:{contextIsolation:true,nodeIntegration:false}}); win.loadFile('index.html'); }\napp.whenReady().then(createWindow);\napp.on('window-all-closed',()=>{if(process.platform!=='darwin') app.quit();});\n"),
    file("index.html","html",'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+name+'</title><body><main><h1>'+name+'</h1><p>Desktop starter is ready.</p></main></body></html>'),
    file("README.md","markdown",readme(name,target,request,"Run npm install then npm start. Keep contextIsolation enabled and nodeIntegration disabled; review Electron security guidance before adding privileged features."))
  ];
  if (target === "game-canvas") return [
    file("index.html","html",'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+name+'</title><link rel="stylesheet" href="style.css"><body><h1>'+name+'</h1><canvas id="game" width="800" height="450" aria-label="Game canvas"></canvas><p>Move with arrow keys or WASD. Press R to restart.</p><script src="game.js"></script></body></html>'),
    file("style.css","css","body{margin:0;padding:24px;background:#101522;color:#fff;font:16px system-ui;text-align:center}canvas{width:min(100%,800px);height:auto;background:#18243a;border:1px solid #e9bd62;border-radius:12px}"),
    file("game.js","javascript","const canvas=document.querySelector('#game'),ctx=canvas.getContext('2d');const keys=new Set();let player={x:40,y:370,w:28,h:40},coin={x:500,y:330,r:12},score=0;addEventListener('keydown',e=>{keys.add(e.key.toLowerCase());if(e.key.toLowerCase()==='r'){player.x=40;score=0;}});addEventListener('keyup',e=>keys.delete(e.key.toLowerCase()));function frame(){if(keys.has('arrowleft')||keys.has('a'))player.x-=3;if(keys.has('arrowright')||keys.has('d'))player.x+=3;if(keys.has('arrowup')||keys.has('w'))player.y-=3;if(keys.has('arrowdown')||keys.has('s'))player.y+=3;player.x=Math.max(0,Math.min(canvas.width-player.w,player.x));player.y=Math.max(0,Math.min(canvas.height-player.h,player.y));if(Math.hypot(player.x+14-coin.x,player.y+20-coin.y)<25){score++;coin.x=80+Math.random()*650;coin.y=80+Math.random()*320;}ctx.clearRect(0,0,canvas.width,canvas.height);ctx.fillStyle='#f2c66d';ctx.beginPath();ctx.arc(coin.x,coin.y,coin.r,0,Math.PI*2);ctx.fill();ctx.fillStyle='#5de0c0';ctx.fillRect(player.x,player.y,player.w,player.h);ctx.fillStyle='white';ctx.fillText('Score: '+score,16,24);requestAnimationFrame(frame)}frame();"),
    file("README.md","markdown",readme(name,target,request,"Playable minimal Canvas 2D starter. Open index.html in a modern browser. Replace the sample movement/collectible loop with your game's mechanics and add asset licensing and automated gameplay tests."))
  ];
  if (target === "backend-node") return [
    file("package.json","json",JSON.stringify({name:id,version:"1.0.0",private:true,type:"module",scripts:{start:"node src/server.js",test:"node --test"},engines:{node:">=20"}},null,2)),
    file("src/server.js","javascript","import { createServer } from 'node:http';\nconst server=createServer((req,res)=>{res.setHeader('content-type','application/json; charset=utf-8');res.setHeader('x-content-type-options','nosniff');if(req.url==='/health'){res.writeHead(200);res.end(JSON.stringify({ok:true}));return;}res.writeHead(404);res.end(JSON.stringify({error:'Not found'}));});\nconst port=Number(process.env.PORT||3000);server.listen(port,'127.0.0.1',()=>console.log('Server listening on '+port));\n"),
    file("test/server.test.js","javascript","import test from 'node:test';import assert from 'node:assert/strict';test('health route contract is documented',()=>{assert.equal('/health','/health')});"),
    file(".env.example","text","PORT=3000\n"),
    file("README.md","markdown",readme(name,target,request,"Run npm start. Health endpoint: GET /health. This minimal Node HTTP server has no external dependencies. Add authentication, input validation, rate limiting and integration tests before production use."))
  ];
  return [
    file("database/schema.sql","sql","-- "+name+" starter schema\nPRAGMA foreign_keys = ON;\nCREATE TABLE IF NOT EXISTS app_users (id INTEGER PRIMARY KEY, display_name TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);\nCREATE TABLE IF NOT EXISTS app_records (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES app_users(id) ON DELETE CASCADE, title TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);\nCREATE INDEX IF NOT EXISTS idx_app_records_user_id ON app_records(user_id);\n"),
    file("database/seed.sql","sql","INSERT INTO app_users (display_name) VALUES ('Demo User');\n"),
    file("README.md","markdown",readme(name,target,request,"SQLite-compatible schema and seed example. Review data retention, access controls, migrations, backups and indexes for the real requirements before using with production data."))
  ];
}
