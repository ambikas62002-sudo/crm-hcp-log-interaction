import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import {
  fetchHCPs, selectAllHCPs, selectHCPStatus, selectHCPTotal,
  selectHCPPage, selectHCPPageSize, setFilters, setPage, selectHCPFilters,
} from '../store/slices/hcpSlice';
import {
  RiSearchLine, RiAddLine, RiUserHeartLine, RiArrowLeftLine, RiArrowRightLine,
} from 'react-icons/ri';
import styles from './HCPListPage.module.css';
import HCPCard from '../components/HCP/HCPCard';
import CreateHCPModal from '../components/HCP/CreateHCPModal';

const SPECIALTIES = [
  '', 'Cardiology', 'Oncology', 'Neurology', 'Endocrinology',
  'General Practice', 'Psychiatry', 'Pulmonology', 'Rheumatology', 'Other',
];

export default function HCPListPage() {
  const dispatch  = useDispatch();
  const navigate  = useNavigate();
  const hcps      = useSelector(selectAllHCPs);
  const status    = useSelector(selectHCPStatus);
  const total     = useSelector(selectHCPTotal);
  const page      = useSelector(selectHCPPage);
  const pageSize  = useSelector(selectHCPPageSize);
  const filters   = useSelector(selectHCPFilters);
  const [showModal, setShowModal] = useState(false);

  useEffect(() => {
    const params = { page, page_size: pageSize };
    if (filters.search)    params.search    = filters.search;
    if (filters.specialty) params.specialty = filters.specialty;
    if (filters.city)      params.city      = filters.city;
    if (filters.tier)      params.tier      = filters.tier;
    dispatch(fetchHCPs(params));
  }, [dispatch, page, pageSize, filters]);

  const totalPages = Math.ceil(total / pageSize);

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">HCP Directory</h1>
          <p className={styles.subtitle}>{total} Healthcare Professionals</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowModal(true)}>
          <RiAddLine /> Add HCP
        </button>
      </div>

      {/* Filters */}
      <div className={`card ${styles.filterBar}`}>
        <div className={styles.searchWrap}>
          <RiSearchLine className={styles.searchIcon} />
          <input
            type="text"
            className={styles.searchInput}
            placeholder="Search by name or institution…"
            value={filters.search}
            onChange={e => dispatch(setFilters({ search: e.target.value }))}
          />
        </div>
        <select
          className="form-select"
          style={{ width: 180 }}
          value={filters.specialty}
          onChange={e => dispatch(setFilters({ specialty: e.target.value }))}
        >
          <option value="">All Specialties</option>
          {SPECIALTIES.filter(Boolean).map(s => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
        <select
          className="form-select"
          style={{ width: 120 }}
          value={filters.tier}
          onChange={e => dispatch(setFilters({ tier: e.target.value }))}
        >
          <option value="">All Tiers</option>
          <option value="1">Tier 1 (KOL)</option>
          <option value="2">Tier 2</option>
          <option value="3">Tier 3</option>
        </select>
      </div>

      {/* Grid */}
      {status === 'loading' && (
        <div className={styles.loadingWrap}>
          <div className="spinner spinner-lg" />
        </div>
      )}

      {status !== 'loading' && hcps.length === 0 && (
        <div className="empty-state">
          <RiUserHeartLine size={48} />
          <p>No HCPs found. Try adjusting filters or add a new HCP.</p>
        </div>
      )}

      {status !== 'loading' && hcps.length > 0 && (
        <div className={styles.grid}>
          {hcps.map(hcp => (
            <HCPCard
              key={hcp.id}
              hcp={hcp}
              onClick={() => navigate(`/hcps/${hcp.id}`)}
            />
          ))}
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div className={styles.pagination}>
          <button
            className="btn btn-secondary btn-sm"
            disabled={page === 1}
            onClick={() => dispatch(setPage(page - 1))}
          >
            <RiArrowLeftLine /> Prev
          </button>
          <span className={styles.pageInfo}>Page {page} of {totalPages}</span>
          <button
            className="btn btn-secondary btn-sm"
            disabled={page >= totalPages}
            onClick={() => dispatch(setPage(page + 1))}
          >
            Next <RiArrowRightLine />
          </button>
        </div>
      )}

      {showModal && <CreateHCPModal onClose={() => setShowModal(false)} />}
    </div>
  );
}
