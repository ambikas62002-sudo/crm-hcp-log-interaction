import React from 'react';
import { RiMapPinLine, RiHospitalLine, RiAddBoxLine } from 'react-icons/ri';
import { useNavigate } from 'react-router-dom';
import styles from './HCPCard.module.css';

const TIER_LABEL = { 1: 'KOL', 2: 'Mid', 3: 'Low' };
const TIER_CLASS = { 1: 'badge-purple', 2: 'badge-blue', 3: 'badge-gray' };

export default function HCPCard({ hcp, onClick }) {
  const navigate = useNavigate();
  const initials = `${hcp.first_name[0]}${hcp.last_name[0]}`.toUpperCase();

  return (
    <div className={`card ${styles.card}`} onClick={onClick} role="button" tabIndex={0}>
      <div className={styles.header}>
        <div className={styles.avatar}>{initials}</div>
        <div className={styles.info}>
          <div className={styles.name}>Dr. {hcp.full_name}</div>
          <div className={styles.specialty}>{hcp.specialty}</div>
        </div>
        <span className={`badge ${TIER_CLASS[hcp.tier] || 'badge-gray'}`}>
          {TIER_LABEL[hcp.tier] || `T${hcp.tier}`}
        </span>
      </div>

      <div className={styles.details}>
        {hcp.institution && (
          <span className={styles.detail}>
            <RiHospitalLine /> {hcp.institution}
          </span>
        )}
        {(hcp.city || hcp.state) && (
          <span className={styles.detail}>
            <RiMapPinLine /> {[hcp.city, hcp.state].filter(Boolean).join(', ')}
          </span>
        )}
      </div>

      <div className={styles.footer}>
        <button
          className="btn btn-primary btn-sm"
          onClick={e => { e.stopPropagation(); navigate(`/log-interaction/${hcp.id}`); }}
        >
          <RiAddBoxLine /> Log Visit
        </button>
      </div>
    </div>
  );
}
