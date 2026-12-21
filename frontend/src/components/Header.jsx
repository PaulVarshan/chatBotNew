import React from 'react';
import { Menu, SquarePen, ChevronDown, Shield } from 'lucide-react';

export default function Header({ onNewChat, messageCount, onOpenAdmin }) {
  return (
    <header className="app-header">
      <div className="header-left">
        <button className="icon-btn menu-btn" aria-label="Open menu" title="Menu">
          <Menu size={20} />
          <span className="brand-dot"></span>
        </button>

        <div className="model-selector">
          <span className="model-name">EPBot</span>
          <ChevronDown size={14} className="model-chevron" />
        </div>
      </div>

      <div className="header-right">
        {onOpenAdmin && (
          <button
            className="icon-btn admin-nav-btn"
            onClick={onOpenAdmin}
            title="Admin panel"
            aria-label="Open admin panel"
          >
            <Shield size={18} />
          </button>
        )}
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
