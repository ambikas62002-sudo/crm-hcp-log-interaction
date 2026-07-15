import React, { useState, useRef, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  sendChatMessage, newSession, clearChatHistory,
  selectAgentMessages, selectAgentStatus, selectAgentSessionId,
  selectAgentToolCallsMade, selectLastInteractionId, addOptimisticMessage,
} from '../../store/slices/agentSlice';
import { RiSendPlaneLine, RiRefreshLine, RiRobotLine, RiUserLine, RiToolsLine } from 'react-icons/ri';
import toast from 'react-hot-toast';
import styles from './AgentChat.module.css';

const SUGGESTIONS = [
  'Log a visit with Dr. Sarah Mitchell today about CardioMax 20mg',
  'Search for oncologists in Chicago',
  'Summarize my notes: HCP was receptive to new dosing data, requested more samples',
  'Schedule a follow-up with Dr. Kim next Monday',
  'Analyze sentiment: The doctor seemed hesitant about side effects but interested in trial data',
];

export default function AgentChat({ preselectedHcpId }) {
  const dispatch    = useDispatch();
  const messages    = useSelector(selectAgentMessages);
  const status      = useSelector(selectAgentStatus);
  const sessionId   = useSelector(selectAgentSessionId);
  const toolCalls   = useSelector(selectAgentToolCallsMade);
  const lastIntId   = useSelector(selectLastInteractionId);

  const [input, setInput]   = useState('');
  const bottomRef           = useRef(null);
  const inputRef            = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const send = async (text) => {
    const msg = (text || input).trim();
    if (!msg) return;
    setInput('');

    // Optimistic user bubble
    dispatch(addOptimisticMessage({
      id:         `opt-${Date.now()}`,
      role:       'user',
      content:    msg,
      created_at: new Date().toISOString(),
    }));

    try {
      await dispatch(sendChatMessage({
        message:       msg,
        sessionId,
        hcpId:         preselectedHcpId || null,
        interactionId: null,
      })).unwrap();
    } catch (err) {
      toast.error('Agent failed to respond. Check your GROQ_API_KEY.');
    }
  };

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); }
  };

  const reset = async () => {
    await dispatch(clearChatHistory(sessionId));
    dispatch(newSession());
    toast.success('New session started');
  };

  return (
    <div className={styles.chatContainer}>
      {/* Toolbar */}
      <div className={styles.toolbar}>
        <div className={styles.toolbarLeft}>
          <RiRobotLine className={styles.botIcon} />
          <div>
            <div className={styles.botName}>CRM AI Assistant</div>
            <div className={styles.botModel}>gemma2-9b-it · LangGraph</div>
          </div>
        </div>
        <div className={styles.toolbarRight}>
          {toolCalls.length > 0 && (
            <div className={styles.toolBadge}>
              <RiToolsLine />
              {toolCalls.length} tool{toolCalls.length > 1 ? 's' : ''} used
            </div>
          )}
          <button className="btn btn-ghost btn-sm" onClick={reset} title="New session">
            <RiRefreshLine /> New Session
          </button>
        </div>
      </div>

      {/* Messages */}
      <div className={styles.messages}>
        {messages.length === 0 && (
          <div className={styles.welcome}>
            <RiRobotLine className={styles.welcomeIcon} />
            <h3>Hi, I'm your CRM Assistant</h3>
            <p>I can log interactions, search HCPs, schedule follow-ups, and analyze sentiment — all via natural language.</p>
            <div className={styles.suggestions}>
              {SUGGESTIONS.map((s, i) => (
                <button key={i} className={styles.suggestionBtn} onClick={() => send(s)}>
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <ChatBubble key={msg.id} msg={msg} />
        ))}

        {status === 'loading' && (
          <div className={styles.thinking}>
            <div className={styles.thinkingDots}>
              <span /><span /><span />
            </div>
            <span>Agent is working…</span>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className={styles.inputArea}>
        <textarea
          ref={inputRef}
          className={styles.input}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Type a message… (e.g. 'Log a visit with Dr. Kim about OncoPrime')"
          rows={2}
          disabled={status === 'loading'}
        />
        <button
          className={`btn btn-primary ${styles.sendBtn}`}
          onClick={() => send()}
          disabled={!input.trim() || status === 'loading'}
          aria-label="Send message"
        >
          {status === 'loading'
            ? <div className="spinner spinner-sm" style={{ borderTopColor: '#fff', borderColor: 'rgba(255,255,255,0.3)' }} />
            : <RiSendPlaneLine size={18} />
          }
        </button>
      </div>
    </div>
  );
}

function ChatBubble({ msg }) {
  const isUser      = msg.role === 'user';
  const isAssistant = msg.role === 'assistant';
  const isError     = msg.role === 'error';

  return (
    <div className={`${styles.bubble} ${isUser ? styles.userBubble : styles.assistantBubble}`}>
      <div className={styles.bubbleAvatar}>
        {isUser ? <RiUserLine /> : <RiRobotLine />}
      </div>
      <div className={`${styles.bubbleContent} ${isError ? styles.errorBubble : ''}`}>
        {msg.tool_calls?.length > 0 && (
          <div className={styles.toolCallRow}>
            {msg.tool_calls.map((t, i) => (
              <span key={i} className={styles.toolTag}><RiToolsLine /> {t}</span>
            ))}
          </div>
        )}
        <div className={styles.bubbleText}>
          {msg.content.split('\n').map((line, i) => (
            <React.Fragment key={i}>{line}{i < msg.content.split('\n').length - 1 && <br />}</React.Fragment>
          ))}
        </div>
        <div className={styles.bubbleTime}>
          {msg.created_at ? new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''}
        </div>
      </div>
    </div>
  );
}
