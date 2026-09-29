import React, { useState, useRef, useEffect } from 'react';
import Header from './components/Header';
import WelcomeScreen from './components/WelcomeScreen';
import ChatMessage from './components/ChatMessage';
import ChatInput from './components/ChatInput';
import TypingIndicator from './components/TypingIndicator';
import { sendMessage, API_BASE_URL } from './services/api';
import './App.css';

// Must match MAX_HISTORY_MESSAGES on the backend (it trims to this anyway)
const MAX_HISTORY_MESSAGES = 10;

let nextMessageId = 0;
const createMessage = (fields) => ({ id: nextMessageId++, ...fields });

export default function App() {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSendMessage = async (text) => {
    if (!text.trim() || isLoading) return;

    // Earlier turns give the bot context for follow-up questions.
    // Connection-error bubbles are UI only, so they are not sent.
    const history = messages
      .filter((msg) => !msg.isError)
      .slice(-MAX_HISTORY_MESSAGES)
      .map(({ role, content }) => ({ role, content }));

    setMessages((prev) => [...prev, createMessage({ role: 'user', content: text })]);
    setIsLoading(true);

    try {
      const response = await sendMessage(text, history);
      setMessages((prev) => [
        ...prev,
        createMessage({ role: 'assistant', content: response, isStreaming: true })
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        createMessage({
          role: 'assistant',
          content: `⚠️ **Connection issue:** ${err.message || 'Unable to reach the assistant.'}\n\nPlease ensure your FastAPI server is running on ${API_BASE_URL}`,
          isStreaming: false,
          isError: true
        })
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewChat = () => {
    setMessages([]);
  };

  return (
    <div className="app-layout">
      <Header onNewChat={handleNewChat} messageCount={messages.length} />

      <main className="chat-viewport">
        {messages.length === 0 ? (
          <WelcomeScreen onSelectPrompt={handleSendMessage} />
        ) : (
          <div className="messages-stream">
            {messages.map((msg) => (
              <ChatMessage
                key={msg.id}
                message={msg}
                onStreamingUpdate={scrollToBottom}
              />
            ))}
            {isLoading && <TypingIndicator />}
            <div ref={messagesEndRef} />
          </div>
        )}
      </main>

      <ChatInput onSendMessage={handleSendMessage} disabled={isLoading} />
    </div>
  );
}
