import React from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { RiMenuLine, RiAddLine, RiNotificationLine } from 'react-icons/ri';
import { toggleSidebar, selectSidebarOpen } from '../../store/slices/uiSlice';
import styles from './Topbar.module.css';

export default function Topbar() {
  const dispatch   = useDispatch();
  const navigate   = useNavigate();
  const sidebarOpen = useSelector(selectSidebarOpen);

  return (
    <header className={styles.topbar}>
      <div className={styles.left}>
        <button
          className={`btn btn-ghost btn-icon ${styles.menuBtn}`}
          onClick={() => dispatch(toggleSidebar())}
          aria-label="Toggle sidebar"
        >
          <RiMenuLine size={20} />
        </button>
        <span className={styles.appName}>AI-First CRM</span>
      </div>

      <div className={styles.right}>
        <button
          className="btn btn-primary btn-sm"
          onClick={() => navigate('/log-interaction')}
        >
          <RiAddLine />
          Log Interaction
        </button>
        <button className="btn btn-ghost btn-icon" aria-label="Notifications">
          <RiNotificationLine size={18} />
        </button>
        <div className={styles.avatar} aria-label="User avatar">
          <span>FR</span>
        </div>
      </div>
    </header>
  );
}
