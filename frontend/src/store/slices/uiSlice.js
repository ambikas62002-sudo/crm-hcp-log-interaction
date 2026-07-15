import { createSlice } from '@reduxjs/toolkit';

const uiSlice = createSlice({
  name: 'ui',
  initialState: {
    sidebarOpen: true,
    logMode: 'form',        // 'form' | 'chat'
    activeModal: null,      // null | 'createHCP' | 'editHCP' | 'followUp'
    modalData: null,
  },
  reducers: {
    toggleSidebar(state) {
      state.sidebarOpen = !state.sidebarOpen;
    },
    setSidebarOpen(state, action) {
      state.sidebarOpen = action.payload;
    },
    setLogMode(state, action) {
      state.logMode = action.payload;
    },
    openModal(state, action) {
      state.activeModal = action.payload.modal;
      state.modalData   = action.payload.data || null;
    },
    closeModal(state) {
      state.activeModal = null;
      state.modalData   = null;
    },
  },
});

export const { toggleSidebar, setSidebarOpen, setLogMode, openModal, closeModal } = uiSlice.actions;
export default uiSlice.reducer;

export const selectSidebarOpen = (s) => s.ui.sidebarOpen;
export const selectLogMode     = (s) => s.ui.logMode;
export const selectActiveModal = (s) => s.ui.activeModal;
export const selectModalData   = (s) => s.ui.modalData;
