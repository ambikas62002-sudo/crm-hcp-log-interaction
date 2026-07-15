import React, { useState } from 'react';
import { useDispatch } from 'react-redux';
import { createHCP } from '../../store/slices/hcpSlice';
import { RiCloseLine } from 'react-icons/ri';
import toast from 'react-hot-toast';
import styles from './CreateHCPModal.module.css';

const SPECIALTIES = [
  'Cardiology', 'Oncology', 'Neurology', 'Endocrinology',
  'General Practice', 'Psychiatry', 'Pulmonology', 'Rheumatology', 'Other',
];

export default function CreateHCPModal({ onClose }) {
  const dispatch = useDispatch();
  const [form, setForm] = useState({
    first_name: '', last_name: '', email: '', phone: '',
    specialty: 'General Practice', institution: '', city: '', state: '',
    npi_number: '', tier: 2, notes: '',
  });
  const [saving, setSaving] = useState(false);

  const change = (e) => setForm(f => ({ ...f, [e.target.name]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    if (!form.first_name || !form.last_name) {
      toast.error('First and last name are required.');
      return;
    }
    setSaving(true);
    try {
      await dispatch(createHCP({ ...form, tier: Number(form.tier) })).unwrap();
      toast.success(`Dr. ${form.first_name} ${form.last_name} added.`);
      onClose();
    } catch (err) {
      toast.error(err.userMessage || 'Failed to create HCP.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className={styles.overlay} onClick={onClose}>
      <div className={`card ${styles.modal}`} onClick={e => e.stopPropagation()}>
        <div className={styles.header}>
          <h2 className={styles.title}>Add New HCP</h2>
          <button className="btn btn-ghost btn-icon" onClick={onClose}><RiCloseLine size={20} /></button>
        </div>

        <form onSubmit={submit} className={styles.form}>
          <div className={styles.row}>
            <div className="form-group">
              <label className="form-label">First Name *</label>
              <input className="form-input" name="first_name" value={form.first_name} onChange={change} required />
            </div>
            <div className="form-group">
              <label className="form-label">Last Name *</label>
              <input className="form-input" name="last_name" value={form.last_name} onChange={change} required />
            </div>
          </div>

          <div className={styles.row}>
            <div className="form-group">
              <label className="form-label">Email</label>
              <input className="form-input" type="email" name="email" value={form.email} onChange={change} />
            </div>
            <div className="form-group">
              <label className="form-label">Phone</label>
              <input className="form-input" name="phone" value={form.phone} onChange={change} />
            </div>
          </div>

          <div className={styles.row}>
            <div className="form-group">
              <label className="form-label">Specialty *</label>
              <select className="form-select" name="specialty" value={form.specialty} onChange={change}>
                {SPECIALTIES.map(s => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Tier</label>
              <select className="form-select" name="tier" value={form.tier} onChange={change}>
                <option value={1}>Tier 1 — KOL</option>
                <option value={2}>Tier 2 — Mid</option>
                <option value={3}>Tier 3 — Low</option>
              </select>
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Institution</label>
            <input className="form-input" name="institution" value={form.institution} onChange={change} />
          </div>

          <div className={styles.row}>
            <div className="form-group">
              <label className="form-label">City</label>
              <input className="form-input" name="city" value={form.city} onChange={change} />
            </div>
            <div className="form-group">
              <label className="form-label">State</label>
              <input className="form-input" name="state" value={form.state} onChange={change} />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">NPI Number</label>
            <input className="form-input" name="npi_number" value={form.npi_number} onChange={change} />
          </div>

          <div className="form-group">
            <label className="form-label">Notes</label>
            <textarea className="form-textarea" name="notes" value={form.notes} onChange={change} rows={3} />
          </div>

          <div className={styles.actions}>
            <button type="button" className="btn btn-secondary" onClick={onClose}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? <><div className="spinner spinner-sm" /> Saving…</> : 'Add HCP'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
