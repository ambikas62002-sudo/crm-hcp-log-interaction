import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import api from '../../services/api';

// ─── Async Thunks ─────────────────────────────────────────────────────────────

export const fetchHCPs = createAsyncThunk('hcps/fetchAll', async (params = {}) => {
  const res = await api.get('/hcps', { params });
  return res.data;
});

export const fetchHCP = createAsyncThunk('hcps/fetchOne', async (id) => {
  const res = await api.get(`/hcps/${id}`);
  return res.data;
});

export const createHCP = createAsyncThunk('hcps/create', async (payload) => {
  const res = await api.post('/hcps', payload);
  return res.data;
});

export const updateHCP = createAsyncThunk('hcps/update', async ({ id, data }) => {
  const res = await api.patch(`/hcps/${id}`, data);
  return res.data;
});

export const deleteHCP = createAsyncThunk('hcps/delete', async (id) => {
  await api.delete(`/hcps/${id}`);
  return id;
});

export const fetchHCPStats = createAsyncThunk('hcps/fetchStats', async (id) => {
  const res = await api.get(`/hcps/${id}/stats`);
  return res.data;
});

// ─── Slice ────────────────────────────────────────────────────────────────────

const hcpSlice = createSlice({
  name: 'hcps',
  initialState: {
    items: [],
    total: 0,
    page: 1,
    pageSize: 20,
    selectedHCP: null,
    stats: null,
    status: 'idle',       // 'idle' | 'loading' | 'succeeded' | 'failed'
    error: null,
    filters: {
      search: '',
      specialty: '',
      city: '',
      tier: '',
    },
  },
  reducers: {
    setSelectedHCP(state, action) {
      state.selectedHCP = action.payload;
    },
    setFilters(state, action) {
      state.filters = { ...state.filters, ...action.payload };
      state.page = 1;
    },
    setPage(state, action) {
      state.page = action.payload;
    },
    clearError(state) {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // fetchHCPs
    builder
      .addCase(fetchHCPs.pending,   (s) => { s.status = 'loading'; })
      .addCase(fetchHCPs.fulfilled, (s, a) => {
        s.status   = 'succeeded';
        s.items    = a.payload.items;
        s.total    = a.payload.total;
        s.page     = a.payload.page;
        s.pageSize = a.payload.page_size;
      })
      .addCase(fetchHCPs.rejected,  (s, a) => { s.status = 'failed'; s.error = a.error.message; });

    // fetchHCP
    builder
      .addCase(fetchHCP.fulfilled, (s, a) => { s.selectedHCP = a.payload; });

    // createHCP
    builder
      .addCase(createHCP.fulfilled, (s, a) => {
        s.items.unshift(a.payload);
        s.total += 1;
      });

    // updateHCP
    builder
      .addCase(updateHCP.fulfilled, (s, a) => {
        const idx = s.items.findIndex(h => h.id === a.payload.id);
        if (idx !== -1) s.items[idx] = a.payload;
        if (s.selectedHCP?.id === a.payload.id) s.selectedHCP = a.payload;
      });

    // deleteHCP
    builder
      .addCase(deleteHCP.fulfilled, (s, a) => {
        s.items = s.items.filter(h => h.id !== a.payload);
        s.total -= 1;
        if (s.selectedHCP?.id === a.payload) s.selectedHCP = null;
      });

    // fetchHCPStats
    builder
      .addCase(fetchHCPStats.fulfilled, (s, a) => { s.stats = a.payload; });
  },
});

export const { setSelectedHCP, setFilters, setPage, clearError } = hcpSlice.actions;
export default hcpSlice.reducer;

// ─── Selectors ────────────────────────────────────────────────────────────────
export const selectAllHCPs       = (state) => state.hcps.items;
export const selectHCPStatus     = (state) => state.hcps.status;
export const selectHCPTotal      = (state) => state.hcps.total;
export const selectSelectedHCP   = (state) => state.hcps.selectedHCP;
export const selectHCPFilters    = (state) => state.hcps.filters;
export const selectHCPPage       = (state) => state.hcps.page;
export const selectHCPPageSize   = (state) => state.hcps.pageSize;
export const selectHCPStats      = (state) => state.hcps.stats;
