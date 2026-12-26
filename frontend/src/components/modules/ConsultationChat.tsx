import React, { useEffect, useState, useRef } from 'react';
import { Button } from '@/components/ui/Button';

interface Message {
  sender: 'patient' | 'practitioner';
  message: string;
  timestamp: string;
  senderName: string;
}

interface ConsultationChatProps {
  roomId: string;
  senderType: 'patient' | 'practitioner';
  senderName: string;
}

export function ConsultationChat({ roomId, senderType, senderName }: ConsultationChatProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [status, setStatus] = useState<'connecting' | 'connected' | 'disconnected'>('connecting');
  const ws = useRef<WebSocket | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Determine WS URL based on current host if possible, fallback to env/localhost
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    // Using hardcoded backend port for local development as per project setup, adapt if deployed
    const wsUrl = `${protocol}//localhost:8000/api/v1/ws/consultation/${roomId}`;
    
    ws.current = new WebSocket(wsUrl);

    ws.current.onopen = () => setStatus('connected');
    ws.current.onclose = () => setStatus('disconnected');
    
    ws.current.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        setMessages((prev) => [...prev, data]);
      } catch (e) {
        console.error("Failed to parse message", e);
      }
    };

    return () => {
      if (ws.current) {
        ws.current.close();
      }
    };
  }, [roomId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || status !== 'connected' || !ws.current) return;

    const msg = {
      sender: senderType,
      senderName,
      message: input.trim()
    };
    ws.current.send(JSON.stringify(msg));
    setInput('');
  };

  return (
    <div className="flex flex-col h-full min-h-[300px] max-h-[500px] bg-pb-900 border border-border-subtle rounded-3xl overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-border-subtle flex justify-between items-center bg-pb-950">
        <h3 className="text-white font-bold text-sm">Live Chat</h3>
        <div className="flex items-center gap-2">
          <span className={`w-2 h-2 rounded-full ${status === 'connected' ? 'bg-green-500' : 'bg-red-500'}`}></span>
          <span className="text-xs text-text-muted capitalize">{status}</span>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {messages.length === 0 && (
          <div className="text-center text-text-muted text-xs mt-4">
            No messages yet. Send a message to start chatting.
          </div>
        )}
        {messages.map((msg, i) => {
          const isMe = msg.sender === senderType;
          return (
            <div key={i} className={`flex flex-col ${isMe ? 'items-end' : 'items-start'}`}>
              <span className="text-[10px] text-text-muted mb-1 px-1">{msg.senderName}</span>
              <div 
                className={`max-w-[85%] p-3 rounded-2xl text-sm ${
                  isMe 
                    ? 'bg-ga-400 text-pb-950 rounded-tr-sm font-medium' 
                    : 'bg-[#070B22] text-white border border-border-subtle rounded-tl-sm'
                }`}
              >
                {msg.message}
              </div>
              <span className="text-[10px] text-text-muted mt-1 px-1">
                {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              </span>
            </div>
          );
        })}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <form onSubmit={sendMessage} className="p-3 bg-pb-950 border-t border-border-subtle flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={status !== 'connected'}
          placeholder={status === 'connected' ? "Type a message..." : "Connecting..."}
          className="flex-1 bg-[#070B22] border border-pb-700 p-2 px-4 rounded-full text-white text-sm focus:border-ga-400 focus:outline-none"
        />
        <Button 
          type="submit" 
          variant="primary" 
          disabled={!input.trim() || status !== 'connected'}
          className="rounded-full px-4"
        >
          Send
        </Button>
      </form>
    </div>
  );
}
