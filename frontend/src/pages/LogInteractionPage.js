import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useParams, useNavigate } from 'react-router-dom';
import { fetchHCPs, selectAllHCPs } from '../store/slices/hcpSlice';
import { setLogMode, selectLogMode } from '../store/slices/uiSlice';
import { RiFileList3Line, RiChat3Line } from 'react-icons/ri';
import styles from './LogInteractionPage.module.css';
import InteractionForm from '../components/Interaction/InteractionForm';
import AgentChat from '../components/Agent/AgentChat';

export default function LogInteractionPage() {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { hcpId } = useParams();
  const hcps    = useSelector(selectAllHCPs);
  const logMode = useSelector(selectLogMode);

  useEffect(() => {
    if (hcps.length === 0) dispatch(fetchHCPs({ page: 1, page_size: 100 }));
  }, [dispatch, hcps.length]);

  const selectedHCP = hcpId ? hcps.find(h => h.id === hcpId) : null;

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">Log Interaction</h1>
          {selectedHCP && (
            <p className={styles.subtitle}>
              with <strong>Dr. {selectedHCP.full_name}</strong> · {selectedHCP.specialty}
            </p>
          )}
        </div>
      </div>

      {/* Mode toggle */}
      <div className={styles.modeToggle}>
        <button
          className={`${styles.modeBtn} ${logMode === 'form' ? styles.modeActive : ''}`}
          onClick={() => dispatch(setLogMode('form'))}
        >
          <RiFileList3Line /> Structured Form
        </button>
        <button
          className={`${styles.modeBtn} ${logMode === 'chat' ? styles.modeActive : ''}`}
          onClick={() => dispatch(setLogMode('chat'))}
        >
          <RiChat3Line /> AI Chat Assistant
        </button>
      </div>

      <div className={styles.body}>
        {logMode === 'form'
          ? <InteractionForm preselectedHcpId={hcpId} hcps={hcps} />
          : <AgentChat preselectedHcpId={hcpId} />
        }
      </div>
    </div>
  );
}
