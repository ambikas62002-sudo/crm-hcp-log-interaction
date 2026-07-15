import React, { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { fetchHCPs, selectAllHCPs, selectHCPTotal } from '../store/slices/hcpSlice';
import { fetchInteractions, selectAllInteractions, selectInteractionTotal } from '../store/slices/interactionSlice';
import { RiUserHeartLine, RiCalendarLine, RiAddBoxLine, RiBrainLine, RiArrowRightLine } from 'react-icons/ri';
import styles from './DashboardPage.module.css';
import { format } from 'date-fns';

const SENTIMENT_COLOR = {
  positive: 'badge-green',
  neutral:  'badge-gray',
  negative: 'badge-red',
  mixed:    'badge-yellow',
};

export default function DashboardPage() {
  const dispatch     = useDispatch();
  const navigate     = useNavigate();
  const hcps         = useSelector(selectAllHCPs);
  const hcpTotal     = useSelector(selectHCPTotal);
  const interactions = useSelector(selectAllInteractions);
  const totalInt     = useSelector(selectInteractionTotal);

  useEffect(() => {
    dispatch(fetchHCPs({ page: 1, page_size: 5 }));
    dispatch(fetchInteractions({ page: 1, page_size: 5 }));
  }, [dispatch]);

  const stats = [
    { label: 'Total HCPs',       value: hcpTotal,  icon: <RiUserHeartLine />, color: '#1a56db' },
    { label: 'Total Interactions', value: totalInt, icon: <RiCalendarLine />, color: '#10b981' },
    { label: 'Pending Follow-Ups', value: '—',      icon: <RiAddBoxLine />,  color: '#f59e0b' },
    { label: 'AI Summaries',       value: interactions.filter(i => i.ai_summary).length, icon: <RiBrainLine />, color: '#7c3aed' },
  ];

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Dashboard</h1>
        <button className="btn btn-primary" onClick={() => navigate('/log-interaction')}>
          <RiAddBoxLine /> Log Interaction
        </button>
      </div>

      {/* Stats */}
      <div className={styles.statsGrid}>
        {stats.map(s => (
          <div key={s.label} className={`card ${styles.statCard}`}>
            <div className={styles.statIcon} style={{ background: s.color + '18', color: s.color }}>
              {s.icon}
            </div>
            <div>
              <div className={styles.statValue}>{s.value}</div>
              <div className={styles.statLabel}>{s.label}</div>
            </div>
          </div>
        ))}
      </div>

      <div className={styles.grid2}>
        {/* Recent Interactions */}
        <div className={`card ${styles.panel}`}>
          <div className={styles.panelHeader}>
            <h2 className={styles.panelTitle}>Recent Interactions</h2>
            <button className="btn btn-ghost btn-sm" onClick={() => navigate('/hcps')}>
              View all <RiArrowRightLine />
            </button>
          </div>
          <div className={styles.list}>
            {interactions.length === 0 && (
              <p className={styles.empty}>No interactions yet. <button className={styles.link} onClick={() => navigate('/log-interaction')}>Log one now →</button></p>
            )}
            {interactions.slice(0, 5).map(i => (
              <div
                key={i.id}
                className={styles.listItem}
                onClick={() => navigate(`/interactions/${i.id}`)}
                role="button"
                tabIndex={0}
              >
                <div className={styles.listItemMain}>
                  <span className={styles.hcpName}>{i.hcp?.full_name || 'Unknown HCP'}</span>
                  <span className={styles.interactionType}>{i.interaction_type}</span>
                </div>
                <div className={styles.listItemMeta}>
                  <span>{format(new Date(i.interaction_date), 'MMM d, yyyy')}</span>
                  {i.sentiment && (
                    <span className={`badge ${SENTIMENT_COLOR[i.sentiment]}`}>
                      {i.sentiment}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* HCP Directory preview */}
        <div className={`card ${styles.panel}`}>
          <div className={styles.panelHeader}>
            <h2 className={styles.panelTitle}>HCP Directory</h2>
            <button className="btn btn-ghost btn-sm" onClick={() => navigate('/hcps')}>
              View all <RiArrowRightLine />
            </button>
          </div>
          <div className={styles.list}>
            {hcps.length === 0 && <p className={styles.empty}>No HCPs loaded.</p>}
            {hcps.slice(0, 5).map(h => (
              <div
                key={h.id}
                className={styles.listItem}
                onClick={() => navigate(`/hcps/${h.id}`)}
                role="button"
                tabIndex={0}
              >
                <div className={styles.hcpAvatar}>
                  {h.first_name[0]}{h.last_name[0]}
                </div>
                <div className={styles.listItemMain}>
                  <span className={styles.hcpName}>Dr. {h.full_name}</span>
                  <span className={styles.hcpSpecialty}>{h.specialty} · {h.institution}</span>
                </div>
                <span className={`badge ${h.tier === 1 ? 'badge-purple' : h.tier === 2 ? 'badge-blue' : 'badge-gray'}`}>
                  T{h.tier}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
