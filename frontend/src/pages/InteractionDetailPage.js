import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useParams, useNavigate } from 'react-router-dom';
import {
  fetchInteraction, selectSelectedInteraction,
  enrichInteraction, selectInteractionEnriching, updateInteraction,
} from '../store/slices/interactionSlice';
import {
  RiArrowLeftLine, RiBrainLine, RiEditLine, RiSaveLine, RiCloseLine,
  RiCalendarLine, RiTimeLine, RiMapPinLine, RiCheckboxCircleLine,
} from 'react-icons/ri';
import toast from 'react-hot-toast';
import styles from './InteractionDetailPage.module.css';
import { format } from 'date-fns';

const SENTIMENT_CLASS = {
  positive: 'badge-green', neutral: 'badge-gray',
  negative: 'badge-red',  mixed:   'badge-yellow',
};

const STATUS_CLASS = {
  draft:               'badge-gray',
  logged:              'badge-blue',
  follow_up_scheduled: 'badge-yellow',
  closed:              'badge-green',
};

export default function InteractionDetailPage() {
  const dispatch   = useDispatch();
  const navigate   = useNavigate();
  const { id }     = useParams();
  const interaction = useSelector(selectSelectedInteraction);
  const enriching  = useSelector(selectInteractionEnriching);
  const [editing, setEditing]   = useState(false);
  const [notes, setNotes]       = useState('');
  const [saving, setSaving]     = useState(false);

  useEffect(() => {
    dispatch(fetchInteraction(id));
  }, [dispatch, id]);

  useEffect(() => {
    if (interaction?.raw_notes) setNotes(interaction.raw_notes);
  }, [interaction?.raw_notes]);

  if (!interaction) {
    return (
      <div className="page-container" style={{ display: 'flex', justifyContent: 'center', padding: 80 }}>
        <div className="spinner spinner-lg" />
      </div>
    );
  }

  const handleEnrich = async () => {
    try {
      await dispatch(enrichInteraction(id)).unwrap();
      toast.success('AI summary updated!');
    } catch {
      toast.error('AI enrichment failed.');
    }
  };

  const handleSaveNotes = async () => {
    setSaving(true);
    try {
      await dispatch(updateInteraction({ id, data: { raw_notes: notes } })).unwrap();
      toast.success('Notes saved.');
      setEditing(false);
    } catch {
      toast.error('Failed to save notes.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="page-container">
      <button className={`btn btn-ghost btn-sm ${styles.back}`} onClick={() => navigate(-1)}>
        <RiArrowLeftLine /> Back
      </button>

      {/* Header */}
      <div className={`card ${styles.header}`}>
        <div className={styles.headerLeft}>
          <h1 className={styles.title}>{interaction.interaction_type}</h1>
          <div className={styles.meta}>
            <span><RiCalendarLine /> {format(new Date(interaction.interaction_date), 'MMMM d, yyyy')}</span>
            {interaction.duration_minutes && (
              <span><RiTimeLine /> {interaction.duration_minutes} min</span>
            )}
            {interaction.location && (
              <span><RiMapPinLine /> {interaction.location}</span>
            )}
          </div>
          {interaction.hcp && (
            <div className={styles.hcpRow}>
              with <strong
                className={styles.hcpLink}
                onClick={() => navigate(`/hcps/${interaction.hcp_id}`)}
                role="button"
                tabIndex={0}
              >
                Dr. {interaction.hcp.full_name}
              </strong>
              <span className="badge badge-gray">{interaction.hcp.specialty}</span>
            </div>
          )}
        </div>
        <div className={styles.headerBadges}>
          <span className={`badge ${STATUS_CLASS[interaction.status] || 'badge-gray'}`}>
            {interaction.status.replace(/_/g, ' ')}
          </span>
          {interaction.sentiment && (
            <span className={`badge ${SENTIMENT_CLASS[interaction.sentiment]}`}>
              {interaction.sentiment}
              {interaction.sentiment_score != null && (
                <> ({interaction.sentiment_score > 0 ? '+' : ''}{interaction.sentiment_score.toFixed(2)})</>
              )}
            </span>
          )}
        </div>
      </div>

      <div className={styles.grid}>
        {/* AI Summary */}
        <div className={`card ${styles.panel}`}>
          <div className={styles.panelHeader}>
            <h2 className={styles.panelTitle}><RiBrainLine /> AI Summary</h2>
            <button
              className="btn btn-secondary btn-sm"
              onClick={handleEnrich}
              disabled={enriching}
            >
              {enriching ? <><div className="spinner spinner-sm" /> Analyzing…</> : <><RiBrainLine /> Re-analyze</>}
            </button>
          </div>
          <div className={styles.panelBody}>
            {interaction.ai_summary ? (
              <p className={styles.summary}>{interaction.ai_summary}</p>
            ) : (
              <div className={styles.noSummary}>
                <p>No AI summary yet.</p>
                <button className="btn btn-primary btn-sm" onClick={handleEnrich} disabled={enriching}>
                  Generate Summary
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Key Topics & Action Items */}
        <div className={styles.sidePanel}>
          {interaction.key_topics?.length > 0 && (
            <div className={`card ${styles.panel}`}>
              <div className={styles.panelHeader}>
                <h2 className={styles.panelTitle}>Key Topics</h2>
              </div>
              <div className={styles.panelBody}>
                <div className={styles.tagList}>
                  {interaction.key_topics.map((t, i) => (
                    <span key={i} className="badge badge-blue">{t}</span>
                  ))}
                </div>
              </div>
            </div>
          )}

          {interaction.action_items?.length > 0 && (
            <div className={`card ${styles.panel}`}>
              <div className={styles.panelHeader}>
                <h2 className={styles.panelTitle}>Action Items</h2>
              </div>
              <div className={styles.panelBody}>
                <ul className={styles.actionList}>
                  {interaction.action_items.map((a, i) => (
                    <li key={i}><RiCheckboxCircleLine className={styles.checkIcon} />{a}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {interaction.products_discussed?.length > 0 && (
            <div className={`card ${styles.panel}`}>
              <div className={styles.panelHeader}>
                <h2 className={styles.panelTitle}>Products Discussed</h2>
              </div>
              <div className={styles.panelBody}>
                <div className={styles.tagList}>
                  {interaction.products_discussed.map((p, i) => (
                    <span key={i} className="badge badge-purple">{p}</span>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Raw Notes */}
      <div className={`card ${styles.panel}`} style={{ marginTop: 20 }}>
        <div className={styles.panelHeader}>
          <h2 className={styles.panelTitle}>Visit Notes</h2>
          {!editing ? (
            <button className="btn btn-secondary btn-sm" onClick={() => setEditing(true)}>
              <RiEditLine /> Edit
            </button>
          ) : (
            <div style={{ display: 'flex', gap: 8 }}>
              <button className="btn btn-ghost btn-sm" onClick={() => setEditing(false)}>
                <RiCloseLine /> Cancel
              </button>
              <button className="btn btn-primary btn-sm" onClick={handleSaveNotes} disabled={saving}>
                {saving ? <div className="spinner spinner-sm" /> : <RiSaveLine />} Save
              </button>
            </div>
          )}
        </div>
        <div className={styles.panelBody}>
          {editing ? (
            <textarea
              className="form-textarea"
              value={notes}
              onChange={e => setNotes(e.target.value)}
              rows={8}
            />
          ) : (
            <p className={styles.rawNotes}>{interaction.raw_notes || 'No notes recorded.'}</p>
          )}
        </div>
      </div>
    </div>
  );
}
