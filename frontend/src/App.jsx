import React, { useState, useRef, useEffect } from 'react';
import Header from './components/Header';
import WelcomeScreen from './components/WelcomeScreen';
import ChatMessage from './components/ChatMessage';
import ChatInput from './components/ChatInput';
import AdminPage from './components/AdminPage';
import { streamMessage, API_BASE_URL } from './services/api';
import './App.css';

const isAdminLocation = () =>
  window.location.pathname === '/admin' || window.location.hash === '#admin';

// Must match MAX_HISTORY_MESSAGES on the backend (it trims to this anyway)
const MAX_HISTORY_MESSAGES = 10;

let nextMessageId = 0;
const createMessage = (fields) => ({ id: nextMessageId++, ...fields });

export default function App() {
  const [showAdmin, setShowAdmin] = useState(isAdminLocation);
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const abortRef = useRef(null);

  useEffect(() => {
    const syncRoute = () => setShowAdmin(isAdminLocation());
    window.addEventListener('popstate', syncRoute);
    window.addEventListener('hashchange', syncRoute);
    return () => {
      window.removeEventListener('popstate', syncRoute);
      window.removeEventListener('hashchange', syncRoute);
    };
  }, []);

  const navigateAdmin = (open) => {
    const targetPath = open ? '/admin' : '/';
    if (window.location.pathname !== targetPath || window.location.hash) {
      window.history.pushState({}, '', targetPath);
    }
    setShowAdmin(open);
  };

  useEffect(() => {
    // Jump instantly while text is streaming in; smooth scrolling on every
    // token makes the page stutter
    messagesEndRef.current?.scrollIntoView({ behavior: isLoading ? 'auto' : 'smooth' });
  }, [messages, isLoading]);

  const updateMessage = (id, update) => {
    setMessages((prev) => prev.map((msg) => (msg.id === id ? { ...msg, ...update(msg) } : msg)));
  };

  const handleSendMessage = async (text) => {
    if (!text.trim() || isLoading) return;

    // Earlier turns give the bot context for follow-up questions.
    // Error bubbles are UI only, so they are not sent.
    const history = messages
      .filter((msg) => !msg.isError && msg.content)
      .slice(-MAX_HISTORY_MESSAGES)
      .map(({ role, content }) => ({ role, content }));

    const reply = createMessage({ role: 'assistant', content: '', sources: [], isStreaming: true });
    setMessages((prev) => [...prev, createMessage({ role: 'user', content: text }), reply]);
    setIsLoading(true);

    const controller = new AbortController();
    abortRef.current = controller;

    const showError = (errorText) => {
      updateMessage(reply.id, (msg) => ({
        content: msg.content ? `${msg.content}\n\n⚠️ ${errorText}` : `⚠️ ${errorText}`,
        isError: true,
      }));
    };

    try {
      await streamMessage(
        text,
        history,
        {
          onSources: (sources) => updateMessage(reply.id, () => ({ sources })),
          onToken: (token) => updateMessage(reply.id, (msg) => ({ content: msg.content + token })),
          onError: showError,
        },
        controller.signal
      );
    } catch (err) {
      if (err.name !== 'AbortError') {
        showError(
          `**Connection issue:** ${err.message || 'Unable to reach the assistant.'}\n\nPlease ensure your FastAPI server is running on ${API_BASE_URL}`
        );
      }
    } finally {
      updateMessage(reply.id, () => ({ isStreaming: false }));
      abortRef.current = null;
      setIsLoading(false);
    }
  };

  const handleNewChat = () => {
    abortRef.current?.abort();
    setMessages([]);
  };

  if (showAdmin) {
    return <AdminPage onBack={() => navigateAdmin(false)} />;
  }

  return (
    <div className="app-layout">
      <Header
        onNewChat={handleNewChat}
        messageCount={messages.length}
        onOpenAdmin={() => navigateAdmin(true)}
      />

      <main className="chat-viewport">
        {messages.length === 0 ? (
          <WelcomeScreen onSelectPrompt={handleSendMessage} />
        ) : (
          <div className="messages-stream">
            {messages.map((msg) => (
              <ChatMessage key={msg.id} message={msg} />
            ))}
            <div ref={messagesEndRef} />
          </div>
        )}
      </main>

      <ChatInput onSendMessage={handleSendMessage} disabled={isLoading} />
    </div>
  );
}
