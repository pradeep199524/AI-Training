'use client';

import { useState, useRef, useEffect } from 'react';
import { Send, Check, X, Loader2, Bot, User, ShieldAlert } from 'lucide-react';

type Message = {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  isApprovalReq?: boolean;
  interruptData?: any;
};

export default function AgentChatbot() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'init',
      role: 'assistant',
      content: 'Hello! I am your Agentic Assistant. I can plan tasks, query databases, check policies, and execute workflows. How can I help you today?',
    }
  ]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [threadId, setThreadId] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const API_BASE = 'http://localhost:8000/agent';

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  const handleSend = async () => {
    if (!input.trim()) return;
    
    const userText = input;
    setInput('');
    const newThreadId = `session_${Date.now()}`;
    setThreadId(newThreadId);
    
    setMessages(prev => [...prev, { id: Date.now().toString(), role: 'user', content: userText }]);
    setIsTyping(true);

    try {
      const res = await fetch(`${API_BASE}/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ thread_id: newThreadId, prompt: userText }),
      });

      const data = await res.json();
      const traces = (data.history || []).join('\n\n');

      if (data.status === 'paused_for_approval') {
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: 'assistant',
          content: traces + '\n\n**Action Approval Required**',
          isApprovalReq: true,
          interruptData: data.interrupt
        }]);
      } else {
        setMessages(prev => [...prev, { id: Date.now().toString(), role: 'assistant', content: traces + '\n\n✅ Workflow Completed Successfully.' }]);
      }
    } catch (error) {
      setMessages(prev => [...prev, { id: Date.now().toString(), role: 'assistant', content: 'Error connecting to backend.' }]);
    } finally {
      setIsTyping(false);
    }
  };

  const handleApproval = async (approved: boolean, msgId: string) => {
    setIsTyping(true);
    
    // Remove the approval buttons from the previous message
    setMessages(prev => prev.map(msg => msg.id === msgId ? { ...msg, isApprovalReq: false } : msg));

    try {
      const res = await fetch(`${API_BASE}/resume`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ thread_id: threadId, approved }),
      });

      const data = await res.json();
      const traces = (data.history || []).join('\n\n');

      setMessages(prev => [...prev, { 
        id: Date.now().toString(), 
        role: 'assistant', 
        content: approved ? `*Action Approved.*\n\n${traces}\n\n✅ Workflow Completed Successfully.` : `❌ Workflow rejected by user.` 
      }]);
    } catch (error) {
      setMessages(prev => [...prev, { id: Date.now().toString(), role: 'assistant', content: 'Error resuming workflow.' }]);
    } finally {
      setIsTyping(false);
    }
  };

  return (
    <div className="flex h-full flex-col bg-zinc-50 dark:bg-zinc-950">
      {/* Header */}
      <div className="border-b border-zinc-200 bg-white p-4 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
        <h1 className="text-xl font-bold text-zinc-900 flex items-center gap-2 dark:text-zinc-50">
          <Bot className="h-6 w-6 text-blue-500" />
          Agentic Chatbot
        </h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400">Goal-driven system with human-in-the-loop approvals.</p>
      </div>

      {/* Chat Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-6">
        {messages.map((msg) => (
          <div key={msg.id} className={`flex gap-4 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.role === 'assistant' && (
              <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-blue-100 text-blue-600 dark:bg-blue-900 dark:text-blue-300">
                <Bot className="h-5 w-5" />
              </div>
            )}
            
            <div className={`flex flex-col gap-2 max-w-[75%] ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
              <div className={`rounded-lg p-4 text-sm whitespace-pre-wrap shadow-sm ${
                msg.role === 'user' 
                  ? 'bg-blue-600 text-white' 
                  : 'bg-white border border-zinc-200 text-zinc-800 dark:bg-zinc-900 dark:border-zinc-800 dark:text-zinc-200'
              }`}>
                {msg.content}
              </div>

              {/* Approval Buttons directly inside the chat */}
              {msg.isApprovalReq && msg.interruptData && (
                <div className="mt-2 rounded-lg border border-amber-200 bg-amber-50 p-4 w-full shadow-sm dark:border-amber-900 dark:bg-amber-950/30">
                  <div className="flex items-center gap-2 text-amber-800 dark:text-amber-500 font-semibold mb-2">
                    <ShieldAlert className="h-5 w-5" />
                    Approval Required
                  </div>
                  <p className="text-sm text-amber-700 dark:text-amber-300 mb-4">{msg.interruptData.question}</p>
                  <div className="flex gap-2">
                    <button 
                      onClick={() => handleApproval(true, msg.id)}
                      className="flex items-center gap-1 bg-amber-600 text-white px-3 py-1.5 rounded text-sm hover:bg-amber-700 transition"
                    >
                      <Check className="h-4 w-4" /> Approve
                    </button>
                    <button 
                      onClick={() => handleApproval(false, msg.id)}
                      className="flex items-center gap-1 bg-transparent border border-amber-600 text-amber-700 px-3 py-1.5 rounded text-sm hover:bg-amber-100 dark:text-amber-400 dark:hover:bg-amber-900/50 transition"
                    >
                      <X className="h-4 w-4" /> Reject
                    </button>
                  </div>
                </div>
              )}
            </div>

            {msg.role === 'user' && (
              <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-zinc-200 text-zinc-600 dark:bg-zinc-800 dark:text-zinc-300">
                <User className="h-5 w-5" />
              </div>
            )}
          </div>
        ))}

        {isTyping && (
          <div className="flex gap-4 justify-start">
            <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-blue-100 text-blue-600 dark:bg-blue-900 dark:text-blue-300">
              <Bot className="h-5 w-5" />
            </div>
            <div className="rounded-lg bg-white border border-zinc-200 p-4 text-sm text-zinc-500 shadow-sm flex items-center gap-2 dark:bg-zinc-900 dark:border-zinc-800 dark:text-zinc-400">
              <Loader2 className="h-4 w-4 animate-spin text-blue-500" />
              Agent is planning and executing tools...
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="border-t border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-900">
        <div className="flex gap-2 max-w-4xl mx-auto">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
            disabled={isTyping}
            className="flex-1 rounded-lg border border-zinc-300 px-4 py-3 text-sm focus:border-blue-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100 disabled:opacity-50"
            placeholder="E.g., Perform compliance check and restart node 102..."
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || isTyping}
            className="flex items-center justify-center rounded-lg bg-blue-600 px-5 py-3 text-white transition hover:bg-blue-700 disabled:opacity-50"
          >
            <Send className="h-5 w-5" />
          </button>
        </div>
      </div>
    </div>
  );
}