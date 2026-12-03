import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { GraduationCap } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function RegisterStudentPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    phone: '',
    password: '',
    college_name: 'KL University, Vaddeswaram',
    student_id_number: '',
    department: '',
    location_consent: true,
  });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await register({ ...form, role: 'student' });
      navigate('/student/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-xl py-6">
      <div className="rounded-2xl border border-[#E6E4DD] bg-white p-6 shadow-soft sm:p-8">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-50 text-[#0F766E]">
            <GraduationCap className="h-5 w-5" />
          </div>
          <div>
            <h1 className="font-display text-xl font-extrabold text-[#18181B]">Student Registration</h1>
            <p className="text-xs text-slate-500">Compare public buses and verified community rides</p>
          </div>
        </div>

        {error && (
          <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Full Name</label>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Phone</label>
              <input
                type="text"
                required
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700">College Email</label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Password (8+ chars)</label>
              <input
                type="password"
                required
                minLength={8}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700">College / University</label>
            <input
              type="text"
              list="vja-colleges"
              value={form.college_name}
              onChange={(e) => setForm({ ...form, college_name: e.target.value })}
              className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
            />
            <datalist id="vja-colleges">
              <option value="KL University, Vaddeswaram" />
              <option value="VIT-AP University, Inavolu" />
              <option value="VR Siddhartha Engineering College, Kanuru" />
              <option value="PVP Siddhartha Institute of Technology, Kanuru" />
              <option value="SRM University AP, Neerukonda" />
              <option value="Andhra Loyola College, Vijayawada" />
              <option value="PB Siddhartha College, Moghalrajpuram" />
              <option value="Maris Stella College, Vijayawada" />
              <option value="SRK Institute of Technology, Enikepadu" />
              <option value="Dhanekula Institute of Engineering & Technology, Ganguru" />
              <option value="KBN College, Kothapeta, Vijayawada" />
              <option value="Potti Sriramulu College (PSCMRCET), Kothapeta, Vijayawada" />
            </datalist>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Student ID</label>
              <input
                type="text"
                value={form.student_id_number}
                onChange={(e) => setForm({ ...form, student_id_number: e.target.value })}
                className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Department</label>
              <input
                type="text"
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
                className="mt-1 w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
              />
            </div>
          </div>

          <label className="flex items-start gap-2 rounded-xl bg-[#F8F7F4] p-3 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={form.location_consent}
              onChange={(e) => setForm({ ...form, location_consent: e.target.checked })}
              className="mt-0.5 rounded text-[#0F766E]"
            />
            <span>I consent to sharing location coordinates for stop discovery, pickup matching, and SOS alerts.</span>
          </label>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-[#0F766E] py-2.5 text-sm font-bold text-white hover:bg-[#115E59] disabled:opacity-60"
          >
            {submitting ? 'Creating Account...' : 'Create Student Account'}
          </button>
        </form>

        <p className="mt-4 text-center text-xs text-slate-500">
          Already registered? <Link to="/login" className="font-semibold text-[#0F766E] hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
