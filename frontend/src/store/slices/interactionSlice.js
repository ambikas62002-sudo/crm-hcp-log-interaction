import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import api from '../../services/api';

// ─── Async Thunks ─────────────────────────────────────────────────────────────

export const fetchInteractions = createAsyncThunk(
  'interactions/fetchAll',
  async (params = {}) => {
    const res = await api.get('/interactions', { params });
    return res.data;
  }
);

export const fetchInteraction = createAsyncThunk(
  'interactions/fetchOne',
  async (id) => {
    const res = await api.get(`/interactions/${id}`);
    return res.data;
  }
);

export const createInteraction = createAsyncThunk(
  'interactions/create',
  async (payload) => {
    const res = await api.post('/interactions', payload);
    return res.data;
  }
);

export const updateInteraction = createAsyncThunk(
  'interactions/update',
  async ({ id, data }) => {
    const res = await api.patch(`/interactions/${id}`, data);
    return res.data;
  }
);

export const deleteInteraction = createAsyncThunk(
  'interactions/delete',
  async (id) => {
    await api.delete(`/interactions/${id}`);
    return id;
  }
);

export const enrichInteraction = createAsyncThunk(
  'interactions/enrich',
  async (id) => {
    const res = await api.post(`/interactions/${id}/enrich`);
    return res.data;
  }
);

export const createFollowUp = createAsyncThunk(
  'interactions/createFollowUp',
  async ({ interactionId, data }) => {
    const res = await api.post(`/interactions/${interactionId}/follow-ups`, data);
    return res.data;
  }
);

// ─── Slice ────────────────────────────────────────────────────────────────────

const interactionSlice = createSlice({
  name: 'interactions',
  initialState: {
    items: [],
    total: 0,
    page: 1,
    pageSize: 20,
    selected: null,
    status: 'idle',
    enriching: false,
    error: null,
    filters: {
      hcp_id: '',
      status: '',
      interaction_type: '',
    },
  },
  reducers: {
    setSelectedInteraction(state, action) {
      state.selected = action.payload;
    },
    setInteractionFilters(state, action) {
      state.filters = { ...state.filters, ...action.payload };
    },
    setInteractionPage(state, action) {
      state.page = action.payload;
    },
    clearInteractionError(state) {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchInteractions.pending,   (s) => { s.status = 'loading'; })
      .addCase(fetchInteractions.fulfilled, (s, a) => {
        s.status   = 'succeeded';
        s.items    = a.payload.items;
        s.total    = a.payload.total;
        s.page     = a.payload.page;
        s.pageSize = a.payload.page_size;
      })
      .addCase(fetchInteractions.rejected,  (s, a) => { s.status = 'failed'; s.error = a.error.message; });

    builder
      .addCase(fetchInteraction.fulfilled, (s, a) => { s.selected = a.payload; });

    builder
      .addCase(createInteraction.fulfilled, (s, a) => {
        s.items.unshift(a.payload);
        s.total += 1;
        s.selected = a.payload;
      });

    builder
      .addCase(updateInteraction.fulfilled, (s, a) => {
        const idx = s.items.findIndex(i => i.id === a.payload.id);
        if (idx !== -1) s.items[idx] = a.payload;
        if (s.selected?.id === a.payload.id) s.selected = a.payload;
      });

    builder
      .addCase(deleteInteraction.fulfilled, (s, a) => {
        s.items = s.items.filter(i => i.id !== a.payload);
        s.total -= 1;
        if (s.selected?.id === a.payload) s.selected = null;
      });

    builder
      .addCase(enrichInteraction.pending,   (s) => { s.enriching = true; })
      .addCase(enrichInteraction.fulfilled, (s, a) => {
        s.enriching = false;
        const idx = s.items.findIndex(i => i.id === a.payload.id);
        if (idx !== -1) s.items[idx] = a.payload;
        if (s.selected?.id === a.payload.id) s.selected = a.payload;
      })
      .addCase(enrichInteraction.rejected, (s) => { s.enriching = false; });
  },
});

export const {
  setSelectedInteraction,
  setInteractionFilters,
  setInteractionPage,
  clearInteractionError,
} = interactionSlice.actions;

export default interactionSlice.reducer;

// ─── Selectors ────────────────────────────────────────────────────────────────
export const selectAllInteractions      = (s) => s.interactions.items;
export const selectInteractionStatus    = (s) => s.interactions.status;
export const selectSelectedInteraction  = (s) => s.interactions.selected;
export const selectInteractionTotal     = (s) => s.interactions.total;
export const selectInteractionEnriching = (s) => s.interactions.enriching;
