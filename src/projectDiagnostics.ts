export type ProjectSourceFile = { path: string; content: string };
export type DiagnosticSeverity = "error" | "warning";
export type ProjectDiagnostic = { severity: DiagnosticSeverity; file: string; message: string };

const basename = (path: string) => path.split("/").pop() ?? path;

/** Fast, deterministic offline checks. This is static validation, not a compiler. */
export function diagnoseProject(files: ProjectSourceFile[]): ProjectDiagnostic[] {
  const diagnostics: ProjectDiagnostic[] = [];
  const counts = new Map<string, number>();
  for (const file of files) {
    const normalized = file.path.replace(/\\/g, "/").replace(/^\\.\\//, "");
    counts.set(normalized, (counts.get(normalized) ?? 0) + 1);
    if (!normalized || normalized.startsWith("/") || normalized.split("/").some(part => part === ".." || part === "")) {
      diagnostics.push({ severity: "error", file: file.path || "(empty path)", message: "Unsafe or invalid project path." });
    }
    if (!file.content.trim()) diagnostics.push({ severity: "error", file: file.path, message: "File is empty." });
  }
  for (const [path, count] of counts) {
    if (count > 1) diagnostics.push({ severity: "error", file: path, message: "Duplicate file path." });
  }

  const paths = new Set(files.map(file => file.path.replace(/\\/g, "/")));
  for (const file of files) {
    if (/\\.html?$/i.test(file.path)) {
      if (!/<!doctype\\s+html/i.test(file.content)) diagnostics.push({ severity: "warning", file: file.path, message: "HTML document is missing <!doctype html>." });
      for (const match of file.content.matchAll(/<script\\b[^>]*\\bsrc=["']([^"'#?]+)(?:[?#][^"']*)?["']/gi)) {
        const ref = match[1].replace(/^\\.\\//, "");
        const candidate = file.path.includes("/") ? file.path.slice(0, file.path.lastIndexOf("/") + 1) + ref : ref;
        if (!paths.has(candidate) && !/^https?:\\/\\//i.test(ref)) diagnostics.push({ severity: "warning", file: file.path, message: "Referenced script not found in project: " + ref });
      }
      for (const match of file.content.matchAll(/<link\\b[^>]*\\bhref=["']([^"'#?]+\\.css)(?:[?#][^"']*)?["']/gi)) {
        const ref = match[1].replace(/^\\.\\//, "");
        const candidate = file.path.includes("/") ? file.path.slice(0, file.path.lastIndexOf("/") + 1) + ref : ref;
        if (!paths.has(candidate) && !/^https?:\\/\\//i.test(ref)) diagnostics.push({ severity: "warning", file: file.path, message: "Referenced stylesheet not found in project: " + ref });
      }
    }
  }
  return diagnostics;
}
