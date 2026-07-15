import { configureStore } from '@reduxjs/toolkit';
import hcpReducer       from './slices/hcpSlice';
import interactionReducer from './slices/interactionSlice';
import agentReducer     from './slices/agentSlice';
import uiReducer        from './slices/uiSlice';

export const store = configureStore({
  reducer: {
    hcps:         hcpReducer,
    interactions: interactionReducer,
    agent:        agentReducer,
    ui:           uiReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({ serializableCheck: false }),
});
