import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Copy, Check, User, Bot } from 'lucide-react';
import TypingIndicator from './TypingIndicator';

const markdownComponents = {
  a: ({ node: _node, ...props }) => (
    <a {...props} target="_blank" rel="noopener noreferrer" className="chat-link" />
  ),
  // Wide tables scroll sideways instead of stretching the chat
  table: ({ node: _node, ...props }) => (
    <div className="table-scroll">
      <table {...props} />
    </div>
  ),
};

function FormattedText({ content }) {
  return (
    <div className="formatted-body">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
        {content}
      </ReactMarkdown>
    </div>
  );
}

export default function ChatMessage({ message }) {
  const isUser = message.role === 'user';
  const [copied, setCopied] = useState(false);

  // Waiting for the first piece of the reply
  if (!isUser && message.isStreaming && !message.content) {
    return <TypingIndicator />;
  }

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard can be blocked (e.g. non-HTTPS pages); nothing useful to show
    }
  };

  return (
    <div className={`message-wrapper ${isUser ? 'user-wrapper' : 'assistant-wrapper'}`}>
      {!isUser && (
        <div className="avatar-icon assistant-avatar">
          <Bot size={18} />
        </div>
      )}

      <div className={`message-content ${isUser ? 'user-content' : 'assistant-content'}`}>
        {isUser ? (
          <div className="formatted-body">{message.content}</div>
        ) : (
          <FormattedText content={message.content} />
        )}
        {message.isStreaming && <span className="streaming-cursor">▍</span>}

        {!isUser && !message.isStreaming && message.sources?.length > 0 && (
          <div className="message-sources">
            Sources: <span>{message.sources.join(' · ')}</span>
          </div>
        )}

        {!isUser && !message.isStreaming && (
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
