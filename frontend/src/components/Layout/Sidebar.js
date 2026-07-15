import React from 'react';
import { NavLink } from 'react-router-dom';
import { useSelector } from 'react-redux';
import {
  RiDashboardLine, RiUserHeartLine, RiAddBoxLine,
  RiListCheck2, RiBrainLine, RiStethoscopeLine,
} from 'react-icons/ri';
import { selectSidebarOpen } from '../../store/slices/uiSlice';
import styles from './Sidebar.module.css';

const NAV_ITEMS = [
  { to: '/',                  icon: <RiDashboardLine />,   label: 'Dashboard' },
  { to: '/hcps',              icon: <RiUserHeartLine />,   label: 'HCP Directory' },
  { to: '/log-interaction',   icon: <RiAddBoxLine />,      label: 'Log Interaction' },
];

export default function Sidebar() {
  const open = useSelector(selectSidebarOpen);

  return (
    <aside className={`${styles.sidebar} ${open ? styles.open : styles.closed}`}>
      {/* Brand */}
      <div className={styles.brand}>
        <RiStethoscopeLine className={styles.brandIcon} />
        <span className={styles.brandText}>PharmaRep CRM</span>
      </div>

      <div className={styles.section}>
        <p className={styles.sectionLabel}>Navigation</p>
        <nav>
          {NAV_ITEMS.map(({ to, icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `${styles.navItem} ${isActive ? styles.active : ''}`
              }
            >
              <span className={styles.navIcon}>{icon}</span>
              <span className={styles.navLabel}>{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className={styles.footer}>
        <div className={styles.aiTag}>
          <RiBrainLine />
          <span>Powered by LangGraph + Groq</span>
        </div>
      </div>
    </aside>
  );
}
