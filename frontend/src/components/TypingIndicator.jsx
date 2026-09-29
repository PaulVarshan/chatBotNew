import React from 'react';
import { Bot } from 'lucide-react';

export default function TypingIndicator() {
  return (
    <div className="message-wrapper assistant-wrapper">
      <div className="avatar-icon assistant-avatar">
        <Bot size={18} />
      </div>

      <div className="message-content assistant-content typing-box">
        <span className="dot"></span>
        <span className="dot"></span>
        <span className="dot"></span>
      </div>
    </div>
  );
}
