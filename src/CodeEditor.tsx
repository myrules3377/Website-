import CodeMirror from "@uiw/react-codemirror";
import { oneDark } from "@codemirror/theme-one-dark";
import { html } from "@codemirror/lang-html";
import { javascript } from "@codemirror/lang-javascript";
import { css } from "@codemirror/lang-css";
import { python } from "@codemirror/lang-python";
import { json } from "@codemirror/lang-json";

type Props = {
  value: string;
  language: string;
  onChange: (value: string) => void;
  readOnly?: boolean;
};

function extensionsFor(language: string) {
  if (language === "html") return [html()];
  if (language === "javascript" || language === "typescript") return [javascript()];
  if (language === "css") return [css()];
  if (language === "python") return [python()];
  if (language === "json") return [json()];
  return [];
}

export default function CodeEditor({ value, language, onChange, readOnly = false }: Props) {
  return (
    <CodeMirror
      value={value}
      height="100%"
      theme={oneDark}
      extensions={extensionsFor(language)}
      onChange={onChange}
      editable={!readOnly}
      readOnly={readOnly}
      basicSetup={{ lineNumbers: true, foldGutter: true, autocompletion: true }}
    />
  );
}
