import { detectExtendedTarget, generateExtendedProject, type ExtendedTarget } from "./extendedPlatformGenerator";
import { detectExtendedTarget, generateExtendedProject, type ExtendedTarget } from "./extendedPlatformGenerator";
import type { BrowserFile } from "./browserGenerator";
export type UniversalTarget = "android-kotlin" | "web" | ExtendedTarget;
const clean = (s: string) => s.replace(/[^a-zA-Z0-9 ]/g, " ").trim().replace(/\s+/g, " ").slice(0, 48) || "My Project";
const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, "").slice(0, 24) || "myproject";
export function inferUniversalTarget(request: string): UniversalTarget { return /\b(android|apk|kotlin|vlc|media player|video player|audio player|music player)\b/i.test(request) ? "android-kotlin" : "web"; }
function androidFiles(project: string, request: string): BrowserFile[] {
 const name = clean(project), pkg = "com.example." + slug(project), path = pkg.replace(/\./g, "/");
 const kotlin = [
 "package " + pkg,
 "import android.content.Intent",
 "import android.net.Uri",
 "import android.os.Bundle",
 "import androidx.activity.ComponentActivity",
 "import androidx.activity.compose.setContent",
 "import androidx.activity.result.contract.ActivityResultContracts",
 "import androidx.compose.foundation.layout.*",
 "import androidx.compose.material3.*",
 "import androidx.compose.runtime.*",
 "import androidx.compose.ui.Modifier",
 "import androidx.compose.ui.unit.dp",
 "import androidx.media3.common.MediaItem",
 "import androidx.media3.common.Player",
 "import androidx.media3.common.util.UnstableApi",
 "import androidx.media3.exoplayer.ExoPlayer",
 "import androidx.media3.ui.compose.PlayerSurface",
 "class MainActivity : ComponentActivity() {",
 " private var player: ExoPlayer? = null",
 " private val picker = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri: Uri? -> uri?.let { contentResolver.takePersistableUriPermission(it, Intent.FLAG_GRANT_READ_URI_PERMISSION); player?.setMediaItem(MediaItem.fromUri(it)); player?.prepare(); player?.play() } }",
 " override fun onCreate(savedInstanceState: Bundle?) { super.onCreate(savedInstanceState); player = ExoPlayer.Builder(this).build(); setContent { MaterialTheme { PlayerHome(player!!, { picker.launch(arrayOf(\"video/*\", \"audio/*\")) }) } } }",
 " override fun onStop() { super.onStop(); player?.pause() }",
 " override fun onDestroy() { player?.release(); player = null; super.onDestroy() }",
 "}",
 "@OptIn(UnstableApi::class)",
 "@Composable fun PlayerHome(player: ExoPlayer, openPicker: () -> Unit) {",
 " var playing by remember { mutableStateOf(false) }",
 " DisposableEffect(player) { val listener = object : Player.Listener { override fun onIsPlayingChanged(value: Boolean) { playing = value } }; player.addListener(listener); onDispose { player.removeListener(listener) } }",
 " Column(Modifier.fillMaxSize().padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {",
 " Text(\"" + name + " Player\", style = MaterialTheme.typography.headlineMedium)",
 " Text(\"Offline local audio/video playback\")",
 " if (player.mediaItemCount > 0) PlayerSurface(player = player, modifier = Modifier.fillMaxWidth().height(240.dp)) else Text(\"Choose a local media file\")",
 " Button(onClick = openPicker, modifier = Modifier.fillMaxWidth()) { Text(\"Open media\") }",
 " Button(onClick = { if (playing) player.pause() else player.play() }, enabled = player.mediaItemCount > 0) { Text(if (playing) \"Pause\" else \"Play\") }",
 " }",
 "}"
 ].join("\n");
 const gradle = 'plugins { id("com.android.application"); id("org.jetbrains.kotlin.android"); id("org.jetbrains.kotlin.plugin.compose") }\nandroid { namespace = "' + pkg + '"; compileSdk = 35; defaultConfig { applicationId = "' + pkg + '"; minSdk = 26; targetSdk = 35; versionCode = 1; versionName = "1.0" }; buildFeatures { compose = true } }\ndependencies { implementation(platform("androidx.compose:compose-bom:2024.12.01")); implementation("androidx.activity:activity-compose:1.10.0"); implementation("androidx.compose.material3:material3"); implementation("androidx.media3:media3-exoplayer:1.5.1"); implementation("androidx.media3:media3-ui-compose:1.5.1") }\n';
 const manifest = '<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application android:theme="@android:style/Theme.Material.Light.NoActionBar" android:label="' + name + '"><activity android:name=".MainActivity" android:exported="true"><intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter></activity></application></manifest>';
 return [
 {name:"settings.gradle.kts",path:"settings.gradle.kts",language:"javascript",content:'pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }; dependencyResolutionManagement { repositories { google(); mavenCentral() } }; rootProject.name = "' + name + '"; include(":app")'},
 {name:"build.gradle.kts",path:"build.gradle.kts",language:"javascript",content:'plugins { id("com.android.application") version "8.7.3" apply false; id("org.jetbrains.kotlin.android") version "2.0.21" apply false; id("org.jetbrains.kotlin.plugin.compose") version "2.0.21" apply false }'},
 {name:"gradle.properties",path:"gradle.properties",language:"javascript",content:"android.useAndroidX=true\nkotlin.code.style=official\n"},
 {name:"app/build.gradle.kts",path:"app/build.gradle.kts",language:"javascript",content:gradle},
 {name:"app/src/main/AndroidManifest.xml",path:"app/src/main/AndroidManifest.xml",language:"html",content:manifest},
 {name:"app/src/main/java/"+path+"/MainActivity.kt",path:"app/src/main/java/"+path+"/MainActivity.kt",language:"kotlin",content:kotlin},
 {name:"README.md",path:"README.md",language:"markdown",content:"# "+name+"\n\nAndroid Compose + Media3 local media-player starter. Open in Android Studio with JDK 17 and Android SDK 35. First build downloads Gradle dependencies. Uses Android document picker; no broad storage permission is required.\n\nNot a full VLC clone yet: playlist management, subtitle tracks, advanced codecs, network streaming, background playback, equalizer and device QA remain future work.\n\nOriginal request:\n"+request}
 ];
}
function webFiles(project: string, request: string): BrowserFile[] {
 const name = clean(project), title = name.replace(/[&<>]/g, "");
 const html = '<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + title + '</title><link rel="stylesheet" href="style.css"></head><body><header><b>' + title + '</b><span>OFFLINE APP</span></header><main><h1>' + title + '</h1><p>' + request.replace(/[&<>]/g, "") + '</p><section><form id="form"><input id="entry" required placeholder="Add an item"><button>Add</button></form><input id="search" placeholder="Search"><ul id="list"></ul></section></main><script src="app.js"></script></body></html>';
 const css = '*{box-sizing:border-box}body{margin:0;background:#090b12;color:#f8f4e9;font:16px system-ui}header{padding:20px 7%;border-bottom:1px solid #ffffff22;display:flex;justify-content:space-between;color:#f2c66d}main{max-width:800px;margin:40px auto;padding:0 18px}h1{font-size:clamp(32px,7vw,58px)}p{line-height:1.7;color:#b8c0ce}section{padding:24px;background:#151b28;border:1px solid #f2c66d55;border-radius:18px}form{display:flex;gap:8px}input{min-width:0;flex:1;padding:13px;background:#090e18;color:white;border:1px solid #ffffff33;border-radius:9px}button{padding:12px 18px;background:#f2c66d;border:0;border-radius:9px}li{padding:12px;border-bottom:1px solid #ffffff22}#search{width:100%;margin-top:14px}' ;
 const js = 'const f=document.querySelector("#form"),e=document.querySelector("#entry"),s=document.querySelector("#search"),l=document.querySelector("#list");let data=[];function draw(){l.replaceChildren();data.filter(x=>x.toLowerCase().includes(s.value.toLowerCase())).forEach(x=>{const li=document.createElement("li");li.textContent=x;l.append(li)})}f.addEventListener("submit",ev=>{ev.preventDefault();if(e.value.trim()){data.push(e.value.trim());e.value="";draw()}});s.addEventListener("input",draw);draw();';
 return [{name:"index.html",path:"index.html",language:"html",content:html},{name:"style.css",path:"style.css",language:"css",content:css},{name:"app.js",path:"app.js",language:"javascript",content:js},{name:"README.md",path:"README.md",language:"markdown",content:"# "+name+"\n\nOffline web-app scaffold. Review and extend the feature logic to match the full specification.\n\nOriginal prompt:\n"+request}];
}
export function generateUniversalProject(project: string, request: string): {target:UniversalTarget;files:BrowserFile[]} { const target=inferUniversalTarget(request); const extended = detectExtendedTarget(request); if (extended) return { target, files: generateExtendedProject(project, request, extended) }; return {target,files:target==="android-kotlin"?androidFiles(project,request):webFiles(project,request)}; }
/** Route to a legacy template only when the whole request asks for that tool.
 * Mentioning notes/tasks as one feature of a larger product must not hijack routing.
 */
export function isLegacyTemplatePrompt(request: string): boolean {
 const text = request.trim().replace(/[.!?]+$/, "");
 const tool = "(?:calculator|calculater|calc|to.?do(?:\\s+(?:list|app|manager))?|task\\s+(?:list|manager)(?:\\s+app)?|notes?\\s+(?:manager|app|organizer)|note.?taking\\s+app)";
 const lead = "^(?:(?:please|kindly)\\s+)?(?:(?:i\\s+(?:want|need)\\s+(?:to\\s+)?)|(?:build|create|make|develop|generate)\\s+)?(?:(?:me|a|an|the)\\s+)?(?:(?:simple|professional|offline|online|premium|vip|modern|basic|advanced)\\s+){0,3}";
 const tail = "(?:\\s+(?:website|web\\s+app|app|application|tool|software))?(?:\\s+(?:with|that|including|featuring)\\b[\\s\\S]*)?$";
 return new RegExp(lead + tool + tail, "i").test(text) || new RegExp("^" + tool + "$", "i").test(text);
}
