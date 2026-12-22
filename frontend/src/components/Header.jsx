import React from 'react';
import { SquarePen } from 'lucide-react';

export default function Header({ onNewChat, messageCount }) {
  return (
    <header className="app-header">
      <div className="header-left">
        <span className="model-name">EPBot</span>
      </div>

      <div className="header-right">
        {messageCount > 0 && (
          <button
            className="icon-btn new-chat-btn"
            onClick={onNewChat}
            title="Start new chat"
            aria-label="New chat"
          >
            <SquarePen size={20} />
          </button>
        )}
      </div>
    </header>
  );
}
