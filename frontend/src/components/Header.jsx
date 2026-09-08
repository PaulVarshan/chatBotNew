import React from 'react';
import { Menu, SquarePen, ChevronDown, Sparkles } from 'lucide-react';

export default function Header({ onNewChat, messageCount }) {
  return (
    <header className="app-header">
      <div className="header-left">
        <button className="icon-btn menu-btn" aria-label="Open menu" title="Menu">
          <Menu size={20} />
          <span className="brand-dot"></span>
        </button>

        <div className="model-selector">
          <span className="model-name">AIESEC Assistant</span>
          <span className="model-badge">IGV RAG</span>
          <ChevronDown size={14} className="model-chevron" />
        </div>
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
