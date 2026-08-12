'use client';

import { useState, useRef, useEffect } from 'react';
import { Send, Loader2, Bot, User, FileText, CheckCircle, BarChart, ShieldCheck, Download } from 'lucide-react';

type ReportData = {
  title: string;
  executive_summary: string;
  key_metrics: string[];
  policy_compliance: string;
  recommended_action: string;
};

type Message = {
  id: string;
  role: 'user' | 'assistant';
  content?: string;
  report?: ReportData;
};

export default function AgentChatbot() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'init',
      role: 'assistant',
      content: 'Hello! I am your Multi-Agent Report Generator. Ask me to generate any department or employee report.',
    }
  ]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const API_BASE = 'http://localhost:8000/agent';

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  const handleSend = async () => {
    if (!input.trim()) return;
    
    const userText = input;
    setInput('');
    
    setMessages(prev => [...prev, { id: Date.now().toString(), role: 'user', content: userText }]);
    setIsTyping(true);

    try {
      const res = await fetch(`${API_BASE}/generate_report`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: userText }),
      });

      if (!res.ok) throw new Error("Failed to generate report");

      const data: ReportData = await res.json();

      setMessages(prev => [...prev, { 
        id: Date.now().toString(), 
        role: 'assistant', 
        report: data 
      }]);

    } catch (error) {
      setMessages(prev => [...prev, { 
        id: Date.now().toString(), 
        role: 'assistant', 
        content: '❌ Error: Failed to generate report.' 
      }]);
    } finally {
      setIsTyping(false);
    }
  };

  // Function to export report card as a PDF
  const handleDownloadPDF = async (reportId: string, title: string) => {
    const element = document.getElementById(`report-${reportId}`);
    if (!element) return;

    // Dynamically import the pro canvas library and jsPDF
    const html2canvas = (await import('html2canvas-pro')).default;
    const { jsPDF } = await import('jspdf');
    
    // Generate the canvas (html2canvas-pro fully supports lab/oklch colors)
    const canvas = await html2canvas(element, { scale: 2 });
    const imgData = canvas.toDataURL('image/jpeg', 0.98);
    
    // Setup the PDF document
    const pdf = new jsPDF({ unit: 'in', format: 'letter', orientation: 'portrait' });
    
    // Calculate dimensions to include your 0.5 inch margin
    const margin = 0.5;
    const pdfWidth = pdf.internal.pageSize.getWidth() - (margin * 2);
    const pdfHeight = (canvas.height * pdfWidth) / canvas.width;
    
    // Add the image to the PDF and save
    pdf.addImage(imgData, 'JPEG', margin, margin, pdfWidth, pdfHeight);
    pdf.save(`${title.replace(/[^a-zA-Z0-9]/g, '_')}.pdf`);
  };

  return (
    <div className="flex h-full flex-col bg-zinc-50 dark:bg-zinc-950">
      {/* Header */}
      <div className="border-b border-zinc-200 bg-white p-4 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
        <h1 className="text-xl font-bold text-zinc-900 flex items-center gap-2 dark:text-zinc-50">
          <Bot className="h-6 w-6 text-indigo-500" />
          Executive Report Agent
        </h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400">Powered by LangGraph Multi-Agent Architecture.</p>
      </div>

      {/* Chat Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-6">
        {messages.map((msg) => (
          <div key={msg.id} className={`flex gap-4 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.role === 'assistant' && (
              <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-600 dark:bg-indigo-900 dark:text-indigo-300">
                <Bot className="h-5 w-5" />
              </div>
            )}
            
            <div className={`flex flex-col gap-2 max-w-[85%] md:max-w-[75%] ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
              
              {msg.content && (
                <div className={`rounded-lg p-4 text-sm whitespace-pre-wrap shadow-sm ${
                  msg.role === 'user' 
                    ? 'bg-indigo-600 text-white' 
                    : 'bg-white border border-zinc-200 text-zinc-800 dark:bg-zinc-900 dark:border-zinc-800 dark:text-zinc-200'
                }`}>
                  {msg.content}
                </div>
              )}

              {/* Report Render with Download Action */}
              {msg.report && (
                <div className="w-full flex flex-col gap-2">
                  <div 
                    id={`report-${msg.id}`} 
                    className="w-full rounded-xl border border-zinc-200 bg-white shadow-sm overflow-hidden dark:border-zinc-800 dark:bg-zinc-900 text-left p-6 space-y-5"
                  >
                    {/* Title & Summary */}
                    <div className="border-b border-zinc-200 pb-4 dark:border-zinc-800">
                      <h3 className="font-bold text-xl text-indigo-900 dark:text-indigo-100 flex items-center gap-2">
                        <FileText className="h-6 w-6 text-indigo-600 dark:text-indigo-400" />
                        {msg.report.title}
                      </h3>
                      <p className="text-sm text-zinc-600 mt-2 dark:text-zinc-400 italic">
                        {msg.report.executive_summary}
                      </p>
                    </div>

                    {/* Metrics */}
                    <div>
                      <h4 className="text-sm font-bold text-zinc-900 dark:text-zinc-100 flex items-center gap-2 mb-2">
                        <BarChart className="h-4 w-4 text-emerald-500" />
                        Database Records & Metrics
                      </h4>
                      <ul className="space-y-1.5 bg-zinc-50 dark:bg-zinc-950/50 p-4 rounded-lg border border-zinc-100 dark:border-zinc-800">
                        {msg.report.key_metrics.map((metric, idx) => (
                          <li key={idx} className="text-sm text-zinc-700 dark:text-zinc-300 flex items-start gap-2">
                            <span className="text-emerald-500 font-bold">•</span>
                            {metric}
                          </li>
                        ))}
                      </ul>
                    </div>

                    {/* Policy */}
                    <div>
                      <h4 className="text-sm font-bold text-zinc-900 dark:text-zinc-100 flex items-center gap-2 mb-2">
                        <ShieldCheck className="h-4 w-4 text-blue-500" />
                        Policy Context
                      </h4>
                      <p className="text-sm text-zinc-700 dark:text-zinc-300 bg-blue-50/50 dark:bg-blue-900/10 p-3.5 rounded-lg border border-blue-100 dark:border-blue-900/30">
                        {msg.report.policy_compliance}
                      </p>
                    </div>

                    {/* Recommendation */}
                    <div>
                      <h4 className="text-sm font-bold text-zinc-900 dark:text-zinc-100 flex items-center gap-2 mb-2">
                        <CheckCircle className="h-4 w-4 text-amber-500" />
                        Recommended Action
                      </h4>
                      <p className="text-sm font-medium text-amber-900 dark:text-amber-200 bg-amber-50 dark:bg-amber-950/30 p-3.5 rounded-lg border border-amber-200 dark:border-amber-900/50">
                        {msg.report.recommended_action}
                      </p>
                    </div>
                  </div>

                  {/* Download PDF Button */}
                  <button
                    onClick={() => handleDownloadPDF(msg.id, msg.report?.title || 'Report')}
                    className="self-end flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 transition shadow-sm"
                  >
                    <Download className="h-4 w-4" />
                    Download PDF Report
                  </button>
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
            <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-600 dark:bg-indigo-900 dark:text-indigo-300">
              <Bot className="h-5 w-5" />
            </div>
            <div className="rounded-lg bg-white border border-zinc-200 p-4 text-sm text-zinc-500 shadow-sm flex items-center gap-2 dark:bg-zinc-900 dark:border-zinc-800 dark:text-zinc-400">
              <Loader2 className="h-4 w-4 animate-spin text-indigo-500" />
              Agents are generating report...
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="border-t border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-900">
        <div className="flex gap-2 max-w-4xl mx-auto">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
            disabled={isTyping}
            className="flex-1 rounded-lg border border-zinc-300 px-4 py-3 text-sm focus:border-indigo-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-100 disabled:opacity-50"
            placeholder="E.g., Engineering Department Report for Bengaluru..."
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || isTyping}
            className="flex items-center justify-center rounded-lg bg-indigo-600 px-5 py-3 text-white transition hover:bg-indigo-700 disabled:opacity-50"
          >
            <Send className="h-5 w-5" />
          </button>
        </div>
      </div>
    </div>
  );
}