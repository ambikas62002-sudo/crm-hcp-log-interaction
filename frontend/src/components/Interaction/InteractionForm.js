import React, { useState } from 'react';
import { useDispatch } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { createInteraction, enrichInteraction } from '../../store/slices/interactionSlice';
import toast from 'react-hot-toast';
import { RiBrainLine, RiSendPlaneLine } from 'react-icons/ri';
import styles from './InteractionForm.module.css';
import { format } from 'date-fns';

const INTERACTION_TYPES = [
  'In-Person Visit', 'Virtual Meeting', 'Phone Call',
  'Email', 'Conference', 'Lunch & Learn', 'Other',
];

const PRODUCTS = [
  'CardioMax 10mg', 'CardioMax 20mg', 'OncoPrime', 'NeuroShield',
  'GlucaRegulate', 'PulmoRelief', 'ArthroEase',
];

export default function InteractionForm({ preselectedHcpId, hcps }) {
  const dispatch  = useDispatch();
  const navigate  = useNavigate();
  const [saving, setSaving] = useState(false);
  const [enriching, setEnriching] = useState(false);

  const [form, setForm] = useState({
    hcp_id:           preselectedHcpId || '',
    interaction_type: 'In-Person Visit',
    interaction_date: format(new Date(), "yyyy-MM-dd'T'HH:mm"),
    duration_minutes: '',
    location:         '',
    raw_notes:        '',
    products_discussed: [],
    action_items:     [''],
  });

  const change = (e) => setForm(f => ({ ...f, [e.target.name]: e.target.value }));

  const toggleProduct = (p) => {
    setForm(f => ({
      ...f,
      products_discussed: f.products_discussed.includes(p)
        ? f.products_discussed.filter(x => x !== p)
        : [...f.products_discussed, p],
    }));
  };

  const setActionItem = (idx, val) => {
    setForm(f => {
      const items = [...f.action_items];
      items[idx] = val;
      return { ...f, action_items: items };
    });
  };

  const addActionItem = () => setForm(f => ({ ...f, action_items: [...f.action_items, ''] }));
  const removeActionItem = (idx) => setForm(f => ({
    ...f, action_items: f.action_items.filter((_, i) => i !== idx),
  }));

  const submit = async (e, withEnrich = false) => {
    e.preventDefault();
    if (!form.hcp_id) { toast.error('Please select an HCP.'); return; }
    if (!form.raw_notes.trim()) { toast.error('Please enter visit notes.'); return; }

    setSaving(true);
    try {
      const payload = {
        ...form,
        duration_minutes: form.duration_minutes ? Number(form.duration_minutes) : null,
        action_items: form.action_items.filter(Boolean),
      };
      const result = await dispatch(createInteraction(payload)).unwrap();
      toast.success('Interaction logged!');

      if (withEnrich && result.id) {
        setEnriching(true);
        try {
          await dispatch(enrichInteraction(result.id)).unwrap();
          toast.success('AI summary generated!');
        } catch {
          toast.error('AI enrichment failed — interaction still saved.');
        } finally {
          setEnriching(false);
        }
      }
      navigate(`/interactions/${result.id}`);
    } catch (err) {
      toast.error(err.userMessage || 'Failed to log interaction.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <form className={`card ${styles.form}`} onSubmit={(e) => submit(e, false)}>
      <div className={styles.section}>
        <h3 className={styles.sectionTitle}>Visit Details</h3>
        <div className={styles.row2}>
          <div className="form-group">
            <label className="form-label">Healthcare Professional *</label>
            <select
              className="form-select"
              name="hcp_id"
              value={form.hcp_id}
              onChange={change}
              required
            >
              <option value="">— Select HCP —</option>
              {hcps.map(h => (
                <option key={h.id} value={h.id}>
                  Dr. {h.full_name} ({h.specialty})
                </option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Interaction Type *</label>
            <select className="form-select" name="interaction_type" value={form.interaction_type} onChange={change}>
              {INTERACTION_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
        </div>

        <div className={styles.row3}>
          <div className="form-group">
            <label className="form-label">Date & Time *</label>
            <input
              className="form-input"
              type="datetime-local"
              name="interaction_date"
              value={form.interaction_date}
              onChange={change}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Duration (minutes)</label>
            <input
              className="form-input"
              type="number"
              name="duration_minutes"
              value={form.duration_minutes}
              onChange={change}
              min={1}
              placeholder="e.g. 30"
            />
          </div>
          <div className="form-group">
            <label className="form-label">Location</label>
            <input className="form-input" name="location" value={form.location} onChange={change} placeholder="e.g. Hospital Office" />
          </div>
        </div>
      </div>

      {/* Products */}
      <div className={styles.section}>
        <h3 className={styles.sectionTitle}>Products Discussed</h3>
        <div className={styles.productGrid}>
          {PRODUCTS.map(p => (
            <label key={p} className={`${styles.productChip} ${form.products_discussed.includes(p) ? styles.productSelected : ''}`}>
              <input
                type="checkbox"
                checked={form.products_discussed.includes(p)}
                onChange={() => toggleProduct(p)}
                style={{ display: 'none' }}
              />
              {p}
            </label>
          ))}
        </div>
      </div>

      {/* Notes */}
      <div className={styles.section}>
        <h3 className={styles.sectionTitle}>Visit Notes *</h3>
        <textarea
          className={`form-textarea ${styles.notes}`}
          name="raw_notes"
          value={form.raw_notes}
          onChange={change}
          placeholder="Describe what was discussed, HCP's reactions, objections, key takeaways…"
          rows={7}
          required
        />
        <p className={styles.hint}>
          <RiBrainLine /> The AI will auto-generate a summary, extract topics, action items, and sentiment from these notes.
        </p>
      </div>

      {/* Action items */}
      <div className={styles.section}>
        <h3 className={styles.sectionTitle}>Action Items</h3>
        <div className={styles.actionItems}>
          {form.action_items.map((item, idx) => (
            <div key={idx} className={styles.actionItemRow}>
              <input
                className="form-input"
                value={item}
                onChange={e => setActionItem(idx, e.target.value)}
                placeholder={`Action item ${idx + 1}`}
              />
              {form.action_items.length > 1 && (
                <button type="button" className="btn btn-ghost btn-sm" onClick={() => removeActionItem(idx)}>✕</button>
              )}
            </div>
          ))}
          <button type="button" className="btn btn-secondary btn-sm" onClick={addActionItem}>
            + Add Item
          </button>
        </div>
      </div>

      {/* Submit */}
      <div className={styles.submitRow}>
        <button
          type="button"
          className="btn btn-secondary"
          onClick={() => navigate('/hcps')}
        >
          Cancel
        </button>
        <button
          type="button"
          className="btn btn-secondary"
          onClick={(e) => submit(e, true)}
          disabled={saving || enriching}
        >
          {enriching ? <><div className="spinner spinner-sm" /> Running AI…</> : <><RiBrainLine /> Save + AI Enrich</>}
        </button>
        <button type="submit" className="btn btn-primary" disabled={saving || enriching}>
          {saving ? <><div className="spinner spinner-sm" /> Saving…</> : <><RiSendPlaneLine /> Save Interaction</>}
        </button>
      </div>
    </form>
  );
}
