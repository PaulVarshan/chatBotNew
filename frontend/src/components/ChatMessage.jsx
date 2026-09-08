import React, { useState, useEffect } from 'react';
import { Copy, Check, User } from 'lucide-react';

function FormattedText({ content, isTyping }) {
  const lines = content.split('\n');

  const renderInline = (str) => {
    const tokens = [];
    const regex = /(\*\*.*?\*\*|https?:\/\/[^\s)]+)/g;
    let m;
    let cursor = 0;

    while ((m = regex.exec(str)) !== null) {
      if (m.index > cursor) {
        tokens.push(str.slice(cursor, m.index));
      }
      tokens.push(m[0]);
      cursor = m.index + m[0].length;
    }
    if (cursor < str.length) {
      tokens.push(str.slice(cursor));
    }

    return tokens.map((token, tIdx) => {
      if (token.startsWith('**') && token.endsWith('**')) {
        return <strong key={tIdx}>{token.slice(2, -2)}</strong>;
      }
      if (token.startsWith('http://') || token.startsWith('https://')) {
        return (
          <a
            key={tIdx}
            href={token}
            target="_blank"
            rel="noopener noreferrer"
            className="chat-link"
          >
            {token}
          </a>
        );
      }
      return token;
    });
  };

  return (
    <div className="formatted-body">
      {lines.map((line, index) => {
        const isLastLine = index === lines.length - 1;
        const trimmed = line.trim();

        if (!trimmed) {
          return (
            <div key={index} className="line-break">
              {isLastLine && isTyping && <span className="streaming-cursor">▍</span>}
            </div>
          );
        }

        // Numbered list
        const numberedMatch = trimmed.match(/^(\d+)\.\s+(.*)/);
        if (numberedMatch) {
          return (
            <div key={index} className="list-item numbered">
              <span className="list-number">{numberedMatch[1]}.</span>
              <span className="list-text">
                {renderInline(numberedMatch[2])}
                {isLastLine && isTyping && <span className="streaming-cursor">▍</span>}
              </span>
            </div>
          );
        }

        // Bullet list
        if (trimmed.startsWith('* ') || trimmed.startsWith('- ')) {
          return (
            <div key={index} className="list-item bullet">
              <span className="list-bullet">•</span>
              <span className="list-text">
                {renderInline(trimmed.slice(2))}
                {isLastLine && isTyping && <span className="streaming-cursor">▍</span>}
              </span>
            </div>
          );
        }

        return (
          <p key={index} className="paragraph">
            {renderInline(trimmed)}
            {isLastLine && isTyping && <span className="streaming-cursor">▍</span>}
          </p>
        );
      })}
    </div>
  );
}

export default function ChatMessage({ message, onStreamingUpdate }) {
  const isUser = message.role === 'user';
  const [copied, setCopied] = useState(false);
  const [displayedLength, setDisplayedLength] = useState(
    message.isStreaming ? 0 : message.content.length
  );
  const [isTyping, setIsTyping] = useState(!!message.isStreaming);

  useEffect(() => {
    if (!message.isStreaming) {
      setDisplayedLength(message.content.length);
      setIsTyping(false);
      return;
    }

    let currentIdx = 0;
    const fullText = message.content;
    const totalLen = fullText.length;

    // Smooth typewriter pace (dynamic so short texts feel natural, longer texts complete in ~2.5s-3.5s)
    const step = Math.max(2, Math.ceil(totalLen / 120));
    const intervalMs = 18;

    const intervalId = setInterval(() => {
      currentIdx = Math.min(currentIdx + step, totalLen);
      setDisplayedLength(currentIdx);

      if (onStreamingUpdate) {
        onStreamingUpdate();
      }

      if (currentIdx >= totalLen) {
        clearInterval(intervalId);
        setIsTyping(false);
      }
    }, intervalMs);

    return () => clearInterval(intervalId);
  }, [message.content, message.isStreaming]);

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const displayedContent = message.content.slice(0, displayedLength);

  return (
    <div className={`message-wrapper ${isUser ? 'user-wrapper' : 'assistant-wrapper'}`}>
      {!isUser && (
        <div className="avatar-icon assistant-avatar">
          <svg viewBox="0 0 24 24" fill="none" className="sparkle-mini">
            <path
              d="M12 0C12 6.627 6.627 12 0 12C6.627 12 12 17.373 12 24C12 17.373 17.373 12 24 12C17.373 12 12 6.627 12 0Z"
              fill="url(#sparkle-msg-grad)"
            />
            <defs>
              <linearGradient id="sparkle-msg-grad" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stopColor="#4facfe" />
                <stop offset="100%" stopColor="#f5576c" />
              </linearGradient>
            </defs>
          </svg>
        </div>
      )}

      <div className={`message-content ${isUser ? 'user-content' : 'assistant-content'}`}>
        <FormattedText content={displayedContent} isTyping={isTyping} />

        {!isUser && !isTyping && (
          <div className="message-actions">
            <button
              className="copy-btn"
              onClick={handleCopy}
              title={copied ? 'Copied to clipboard' : 'Copy answer'}
            >
              {copied ? (
                <>
                  <Check size={14} className="copied-icon" />
                  <span>Copied</span>
                </>
              ) : (
                <>
                  <Copy size={14} />
                  <span>Copy</span>
                </>
              )}
            </button>
          </div>
        )}
      </div>

      {isUser && (
        <div className="avatar-icon user-avatar">
          <User size={16} />
        </div>
      )}
    </div>
  );
}
