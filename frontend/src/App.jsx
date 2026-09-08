import React, { useState, useRef, useEffect } from 'react';
import Header from './components/Header';
import WelcomeScreen from './components/WelcomeScreen';
import ChatMessage from './components/ChatMessage';
import ChatInput from './components/ChatInput';
import TypingIndicator from './components/TypingIndicator';
import { sendMessage } from './services/api';
import './App.css';

export default function App() {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSendMessage = async (text) => {
    if (!text.trim() || isLoading) return;

    setError(null);
    const userMessage = { role: 'user', content: text };
    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);

    try {
      const response = await sendMessage(text);
      const assistantMessage = { role: 'assistant', content: response, isStreaming: true };
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err) {
      setError(err.message || 'Something went wrong while connecting to the assistant.');
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `⚠️ **Connection issue:** ${err.message || 'Unable to reach the assistant.'}\n\nPlease ensure your FastAPI server is running on \`http://127.0.0.1:8000\`.`,
          isStreaming: false
        }
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewChat = () => {
    setMessages([]);
    setError(null);
  };

  return (
    <div className="app-layout">
      <Header onNewChat={handleNewChat} messageCount={messages.length} />

      <main className="chat-viewport">
        {messages.length === 0 ? (
          <WelcomeScreen onSelectPrompt={handleSendMessage} />
        ) : (
          <div className="messages-stream">
            {messages.map((msg, index) => (
              <ChatMessage 
                key={index} 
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
