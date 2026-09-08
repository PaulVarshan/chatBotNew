import React from 'react';

export default function TypingIndicator() {
  return (
    <div className="message-wrapper assistant-wrapper">
      <div className="avatar-icon">
        <svg viewBox="0 0 24 24" fill="none" className="sparkle-mini">
          <path
            d="M12 0C12 6.627 6.627 12 0 12C6.627 12 12 17.373 12 24C12 17.373 17.373 12 24 12C17.373 12 12 6.627 12 0Z"
            fill="url(#sparkle-mini-grad)"
          />
          <defs>
            <linearGradient id="sparkle-mini-grad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#4facfe" />
              <stop offset="100%" stopColor="#f5576c" />
            </linearGradient>
          </defs>
        </svg>
      </div>

      <div className="message-content assistant-content typing-box">
        <span className="dot"></span>
        <span className="dot"></span>
        <span className="dot"></span>
      </div>
    </div>
  );
}
