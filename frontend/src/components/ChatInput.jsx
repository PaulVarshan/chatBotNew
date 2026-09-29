import React, { useState, useRef, useEffect } from 'react';
import { Plus, ArrowUp } from 'lucide-react';

export default function ChatInput({ onSendMessage, disabled }) {
  const [input, setInput] = useState('');
  const textareaRef = useRef(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 140)}px`;
    }
  }, [input]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || disabled) return;
    onSendMessage(input.trim());
    setInput('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="chat-input-wrapper">
      <form className="chat-pill-form" onSubmit={handleSubmit}>
        <button
          type="button"
          className="input-action-btn"
          title="Attach or Options"
          aria-label="Options"
        >
          <Plus size={20} />
        </button>

        <textarea
          ref={textareaRef}
          rows={1}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask EPBot..."
          maxLength={2000}
          className="chat-textarea"
          disabled={disabled}
        />

        <button
          type="submit"
          className={`send-btn ${input.trim() && !disabled ? 'active' : ''}`}
          disabled={!input.trim() || disabled}
          aria-label="Send message"
          title="Send"
        >
          <ArrowUp size={18} />
        </button>
      </form>
      <div className="footer-disclaimer">
        EPBot may make mistakes. Verify critical visa information with official authorities.
      </div>
    </div>
  );
}
