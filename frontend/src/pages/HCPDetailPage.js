import React, { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useParams, useNavigate } from 'react-router-dom';
import { fetchHCP, selectSelectedHCP, fetchHCPStats, selectHCPStats } from '../store/slices/hcpSlice';
import { fetchInteractions, selectAllInteractions } from '../store/slices/interactionSlice';
import {
  RiArrowLeftLine, RiAddBoxLine, RiMapPinLine,
  RiHospitalLine, RiPhoneLine, RiMailLine, RiUserLine,
} from 'react-icons/ri';
import styles from './HCPDetailPage.module.css';
import { format } from 'date-fns';

const SENTIMENT_CLASS = {
  positive: 'badge-green', neutral: 'badge-gray',
  negative: 'badge-red',  mixed:   'badge-yellow',
};

const TIER_CLASS = { 1: 'badge-purple', 2: 'badge-blue', 3: 'badge-gray' };
const TIER_LABEL = { 1: 'KOL',          2: 'Mid-Tier',   3: 'Low-Tier'  };

export default function HCPDetailPage() {
  const dispatch     = useDispatch();
  const navigate     = useNavigate();
  const { id }       = useParams();
  const hcp          = useSelector(selectSelectedHCP);
  const stats        = useSelector(selectHCPStats);
  const interactions = useSelector(selectAllInteractions);

  useEffect(() => {
    dispatch(fetchHCP(id));
    dispatch(fetchHCPStats(id));
    dispatch(fetchInteractions({ hcp_id: id, page: 1, page_size: 50 }));
  }, [dispatch, id]);

  if (!hcp) {
    return (
      <div className="page-container">
        <div style={{ display: 'flex', justifyContent: 'center', padding: 80 }}>
          <div className="spinner spinner-lg" />
        </div>
      </div>
    );
  }

  const initials = `${hcp.first_name[0]}${hcp.last_name[0]}`.toUpperCase();

  return (
    <div className="page-container">
      {/* Back */}
      <button className={`btn btn-ghost btn-sm ${styles.back}`} onClick={() => navigate('/hcps')}>
        <RiArrowLeftLine /> Back to Directory
      </button>

      {/* Header */}
      <div className={`card ${styles.profileCard}`}>
        <div className={styles.profileLeft}>
          <div className={styles.avatar}>{initials}</div>
          <div>
            <h1 className={styles.name}>Dr. {hcp.full_name}</h1>
            <p className={styles.specialty}>{hcp.specialty}</p>
            <div className={styles.badges}>
              <span className={`badge ${TIER_CLASS[hcp.tier]}`}>
                {TIER_LABEL[hcp.tier] || `Tier ${hcp.tier}`}
              </span>
              {!hcp.is_active && <span className="badge badge-red">Inactive</span>}
            </div>
          </div>
        </div>

        <div className={styles.profileDetails}>
          {hcp.institution && (
            <div className={styles.detailRow}><RiHospitalLine />{hcp.institution}</div>
          )}
          {(hcp.city || hcp.state) && (
            <div className={styles.detailRow}><RiMapPinLine />{[hcp.city, hcp.state].filter(Boolean).join(', ')}</div>
          )}
          {hcp.phone && <div className={styles.detailRow}><RiPhoneLine />{hcp.phone}</div>}
          {hcp.email && <div className={styles.detailRow}><RiMailLine />{hcp.email}</div>}
          {hcp.npi_number && <div className={styles.detailRow}><RiUserLine />NPI: {hcp.npi_number}</div>}
        </div>

        <div className={styles.profileActions}>
          <button
            className="btn btn-primary"
            onClick={() => navigate(`/log-interaction/${hcp.id}`)}
          >
            <RiAddBoxLine /> Log Interaction
          </button>
        </div>
      </div>

      {/* Stats */}
      {stats && (
        <div className={styles.statsRow}>
          <div className={`card ${styles.statBox}`}>
            <div className={styles.statNum}>{stats.total_interactions}</div>
            <div className={styles.statLbl}>Total Interactions</div>
          </div>
          <div className={`card ${styles.statBox}`}>
            <div className={styles.statNum}>
              {stats.last_interaction_date
                ? format(new Date(stats.last_interaction_date), 'MMM d, yyyy')
                : '—'}
            </div>
            <div className={styles.statLbl}>Last Interaction</div>
          </div>
          {Object.entries(stats.sentiment_distribution || {}).map(([k, v]) => (
            <div key={k} className={`card ${styles.statBox}`}>
              <div className={styles.statNum}>{v}</div>
              <div className={styles.statLbl}>{k.charAt(0).toUpperCase() + k.slice(1)}</div>
            </div>
          ))}
        </div>
      )}

      {/* Interaction History */}
      <div className={`card ${styles.historyCard}`}>
        <div className={styles.historyHeader}>
          <h2 className={styles.historyTitle}>Interaction History</h2>
          <span className={styles.count}>{interactions.length} interactions</span>
        </div>

        {interactions.length === 0 ? (
          <div className="empty-state">
            <p>No interactions logged yet.</p>
            <button className="btn btn-primary btn-sm" onClick={() => navigate(`/log-interaction/${hcp.id}`)}>
              Log First Interaction
            </button>
          </div>
        ) : (
          <div className={styles.timeline}>
            {interactions.map(i => (
              <div
                key={i.id}
                className={styles.timelineItem}
                onClick={() => navigate(`/interactions/${i.id}`)}
                role="button"
                tabIndex={0}
              >
                <div className={styles.timelineDot} />
                <div className={styles.timelineContent}>
                  <div className={styles.timelineHeader}>
                    <span className={styles.timelineType}>{i.interaction_type}</span>
                    <span className={styles.timelineDate}>
                      {format(new Date(i.interaction_date), 'MMM d, yyyy')}
                    </span>
                    {i.sentiment && (
                      <span className={`badge ${SENTIMENT_CLASS[i.sentiment]}`}>{i.sentiment}</span>
                    )}
                  </div>
                  {i.ai_summary && (
                    <p className={styles.timelineSummary}>{i.ai_summary}</p>
                  )}
                  {i.products_discussed?.length > 0 && (
                    <div className={styles.products}>
                      {i.products_discussed.map(p => (
                        <span key={p} className="badge badge-blue">{p}</span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
