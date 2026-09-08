import React from 'react';

const SUGGESTIONS = [
  {
    title: 'Visa Extension',
    desc: 'How can I extend my visa for Sri Lanka?',
    prompt: 'How can I extend my visa?'
  },
  {
    title: 'Required Documents',
    desc: 'What documents and image sizes are needed for extension?',
    prompt: 'What documents and image sizes do I need for the visa extension?'
  },
  {
    title: 'Living Costs',
    desc: 'What is the estimated budget and cost of living?',
    prompt: 'What is the cost of living and budget in Sri Lanka?'
  },
  {
    title: 'Currency & Cash',
    desc: 'What currency and banknote denominations are used?',
    prompt: 'What is the currency in Sri Lanka and what banknote denominations are used?'
  }
];

export default function WelcomeScreen({ onSelectPrompt }) {
  return (
    <div className="welcome-container">
      <div className="sparkle-icon-wrapper">
        <svg
          className="gemini-sparkle"
          viewBox="0 0 24 24"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          <path
            d="M12 0C12 6.627 6.627 12 0 12C6.627 12 12 17.373 12 24C12 17.373 17.373 12 24 12C17.373 12 12 6.627 12 0Z"
            fill="url(#sparkle-gradient)"
          />
          <defs>
            <linearGradient
              id="sparkle-gradient"
              x1="0%"
              y1="0%"
              x2="100%"
              y2="100%"
            >
              <stop offset="0%" stopColor="#4facfe" />
              <stop offset="35%" stopColor="#00f2fe" />
              <stop offset="70%" stopColor="#f093fb" />
              <stop offset="100%" stopColor="#f5576c" />
            </linearGradient>
          </defs>
        </svg>
      </div>

      <h1 className="welcome-title">What should we focus on?</h1>
      <p className="welcome-subtitle">
        Ask anything about your AIESEC exchange, visa guidelines, or staying in Sri Lanka.
      </p>

      <div className="suggestions-grid">
        {SUGGESTIONS.map((item, index) => (
          <button
            key={index}
            className="suggestion-chip"
            onClick={() => onSelectPrompt(item.prompt)}
          >
            <span className="suggestion-title">{item.title}</span>
            <span className="suggestion-desc">{item.desc}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
