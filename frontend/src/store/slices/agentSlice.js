import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import api from '../../services/api';
import { v4 as uuidv4 } from 'uuid';

// ─── Async Thunks ─────────────────────────────────────────────────────────────

export const sendChatMessage = createAsyncThunk(
  'agent/sendMessage',
  async ({ message, sessionId, hcpId, interactionId }, { rejectWithValue }) => {
    try {
      const res = await api.post('/agent/chat', {
        session_id: sessionId,
        message,
        hcp_id: hcpId || null,
        interaction_id: interactionId || null,
      });
      return res.data;
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Agent error');
    }
  }
);

export const fetchChatHistory = createAsyncThunk(
  'agent/fetchHistory',
  async (sessionId) => {
    const res = await api.get(`/agent/history/${sessionId}`);
    return { sessionId, messages: res.data };
  }
);

export const clearChatHistory = createAsyncThunk(
  'agent/clearHistory',
  async (sessionId) => {
    await api.delete(`/agent/history/${sessionId}`);
    return sessionId;
  }
);

// ─── Slice ────────────────────────────────────────────────────────────────────

const agentSlice = createSlice({
  name: 'agent',
  initialState: {
    sessionId: uuidv4(),
    messages: [],           // { id, role, content, tool_name, created_at }
    status: 'idle',         // 'idle' | 'loading' | 'failed'
    error: null,
    lastInteractionId: null,
    lastFollowUpId: null,
    toolCallsMade: [],
  },
  reducers: {
    newSession(state) {
      state.sessionId     = uuidv4();
      state.messages      = [];
      state.error         = null;
      state.lastInteractionId = null;
      state.lastFollowUpId    = null;
      state.toolCallsMade     = [];
    },
    addOptimisticMessage(state, action) {
      state.messages.push(action.payload);
    },
    clearAgentError(state) {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendChatMessage.pending, (s, a) => {
        s.status = 'loading';
        s.error  = null;
      })
      .addCase(sendChatMessage.fulfilled, (s, a) => {
        s.status = 'idle';
        const { reply, tool_calls, interaction_id, follow_up_id, session_id } = a.payload;
        s.messages.push({
          id:         Date.now().toString(),
          role:       'assistant',
          content:    reply,
          tool_calls: tool_calls || [],
          created_at: new Date().toISOString(),
        });
        if (interaction_id) s.lastInteractionId = interaction_id;
        if (follow_up_id)   s.lastFollowUpId    = follow_up_id;
        if (tool_calls?.length) s.toolCallsMade = [...s.toolCallsMade, ...tool_calls];
      })
      .addCase(sendChatMessage.rejected, (s, a) => {
        s.status = 'idle';
        s.error  = a.payload || a.error.message;
        s.messages.push({
          id:         Date.now().toString(),
          role:       'error',
          content:    a.payload || 'Something went wrong. Please try again.',
          created_at: new Date().toISOString(),
        });
      });

    builder
      .addCase(fetchChatHistory.fulfilled, (s, a) => {
        s.messages = a.payload.messages.map(m => ({
          id:         m.id,
          role:       m.role,
          content:    m.content,
          tool_name:  m.tool_name,
          created_at: m.created_at,
        }));
      });

    builder
      .addCase(clearChatHistory.fulfilled, (s) => {
        s.messages = [];
        s.toolCallsMade = [];
        s.lastInteractionId = null;
        s.lastFollowUpId    = null;
      });
  },
});

export const { newSession, addOptimisticMessage, clearAgentError } = agentSlice.actions;
export default agentSlice.reducer;

// ─── Selectors ────────────────────────────────────────────────────────────────
export const selectAgentMessages       = (s) => s.agent.messages;
export const selectAgentStatus         = (s) => s.agent.status;
export const selectAgentSessionId      = (s) => s.agent.sessionId;
export const selectAgentError          = (s) => s.agent.error;
export const selectAgentToolCallsMade  = (s) => s.agent.toolCallsMade;
export const selectLastInteractionId   = (s) => s.agent.lastInteractionId;
