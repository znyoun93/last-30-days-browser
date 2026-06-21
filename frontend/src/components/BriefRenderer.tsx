import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export function BriefRenderer({ markdown }: { markdown: string }) {
  return (
    <article className="prose prose-invert max-w-[680px] prose-a:text-indigo-400 prose-strong:text-white">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{markdown}</ReactMarkdown>
    </article>
  );
}
