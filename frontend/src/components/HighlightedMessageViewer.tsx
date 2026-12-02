import React from 'react';

interface Props {
  text: string;
  phrases: string[];
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

export const HighlightedMessageViewer: React.FC<Props> = ({ text, phrases }) => {
  const validPhrases = Array.from(
    new Set(phrases.map((p) => p.trim()).filter((p) => p.length >= 2))
  ).sort((a, b) => b.length - a.length);

  if (validPhrases.length === 0) {
    return (
      <p className="whitespace-pre-wrap break-words text-sm text-slate-800 leading-relaxed">
        {text}
      </p>
    );
  }

  const regex = new RegExp(`(${validPhrases.map(escapeRegExp).join('|')})`, 'gi');
  const segments = text.split(regex);
  const lowerSet = new Set(validPhrases.map((p) => p.toLowerCase()));

  return (
    <p className="whitespace-pre-wrap break-words text-sm text-slate-800 leading-relaxed">
      {segments.map((segment, index) => {
        if (lowerSet.has(segment.toLowerCase())) {
          return (
            <mark
              key={`${index}-${segment.slice(0, 12)}`}
              className="bg-red-100 text-red-950 font-semibold px-1 py-0.5 rounded border border-red-300"
            >
              {segment}
            </mark>
          );
        }
        return <React.Fragment key={index}>{segment}</React.Fragment>;
      })}
    </p>
  );
};
