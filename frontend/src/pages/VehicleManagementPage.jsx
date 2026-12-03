import React, { useEffect, useState } from 'react';
import { Car, FileCheck, Plus } from 'lucide-react';
import api from '../services/api';

export default function VehicleManagementPage() {
  const [vehicles, setVehicles] = useState([]);
  const [form, setForm] = useState({
    vehicle_type: 'bike',
    make_model: '',
    registration_number: '',
    color: '',
    seating_capacity: 2,
  });
  const [docForm, setDocForm] = useState({ vehicleId: '', document_type: 'rc', document_reference: '' });
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');

  const loadVehicles = () => {
    api
      .get('/api/vehicles')
      .then((res) => {
        setVehicles(res.data);
        if (res.data.length > 0 && !docForm.vehicleId) {
          setDocForm((p) => ({ ...p, vehicleId: res.data[0].id }));
        }
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadVehicles();
  }, []);

  const addVehicle = async (e) => {
    e.preventDefault();
    setError('');
    setMsg('');
    try {
      await api.post('/api/vehicles', { ...form, seating_capacity: Number(form.seating_capacity) });
      setForm({ vehicle_type: 'bike', make_model: '', registration_number: '', color: '', seating_capacity: 2 });
      setMsg('Vehicle registered and queued for admin verification.');
      loadVehicles();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to register vehicle.');
    }
  };

  const addDocument = async (e) => {
    e.preventDefault();
    setError('');
    setMsg('');
    try {
      await api.post(`/api/vehicles/${docForm.vehicleId}/documents`, {
        document_type: docForm.document_type,
        document_reference: docForm.document_reference,
      });
      setDocForm((p) => ({ ...p, document_reference: '' }));
      setMsg('Document submitted for review.');
      loadVehicles();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to submit document.');
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="font-display text-2xl font-extrabold text-[#18181B]">Vehicle &amp; Document Verification</h1>
      {msg && <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-900">{msg}</div>}
      {error && <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-800">{error}</div>}

      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={addVehicle} className="space-y-3 rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-1.5 font-display text-sm font-bold text-[#18181B]">
            <Plus className="h-4 w-4 text-[#0F766E]" /> Add Vehicle
          </h2>
          <div className="grid grid-cols-2 gap-3">
            <select
              value={form.vehicle_type}
              onChange={(e) => setForm({ ...form, vehicle_type: e.target.value, seating_capacity: e.target.value === 'car' ? 4 : 2 })}
              className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
            >
              <option value="bike">Motorcycle / Bike</option>
              <option value="scooter">Scooter</option>
              <option value="car">Car</option>
              <option value="auto">Auto</option>
            </select>
            <input
              type="number"
              min={1}
              max={8}
              value={form.seating_capacity}
              onChange={(e) => setForm({ ...form, seating_capacity: e.target.value })}
              className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
            />
          </div>
          <input
            type="text"
            required
            placeholder="Make & Model (e.g. Honda Shine 125)"
            value={form.make_model}
            onChange={(e) => setForm({ ...form, make_model: e.target.value })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
          />
          <div className="grid grid-cols-2 gap-3">
            <input
              type="text"
              required
              placeholder="Reg # (AP16XY1234)"
              value={form.registration_number}
              onChange={(e) => setForm({ ...form, registration_number: e.target.value })}
              className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="Color"
              value={form.color}
              onChange={(e) => setForm({ ...form, color: e.target.value })}
              className="rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
            />
          </div>
          <button type="submit" className="w-full rounded-xl bg-[#0F766E] py-2.5 text-sm font-bold text-white hover:bg-[#115E59]">
            Save Vehicle
          </button>
        </form>

        <form onSubmit={addDocument} className="space-y-3 rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
          <h2 className="flex items-center gap-1.5 font-display text-sm font-bold text-[#18181B]">
            <FileCheck className="h-4 w-4 text-[#0F766E]" /> Upload Verification Document Metadata
          </h2>
          <select
            required
            value={docForm.vehicleId}
            onChange={(e) => setDocForm({ ...docForm, vehicleId: e.target.value })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
          >
            {vehicles.length === 0 && <option value="">Add a vehicle first</option>}
            {vehicles.map((v) => <option key={v.id} value={v.id}>{v.make_model} ({v.registration_number})</option>)}
          </select>
          <select
            value={docForm.document_type}
            onChange={(e) => setDocForm({ ...docForm, document_type: e.target.value })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
          >
            <option value="rc">Registration Certificate (RC)</option>
            <option value="insurance">Vehicle Insurance</option>
            <option value="license">Driving License</option>
            <option value="puc">PUC Certificate</option>
          </select>
          <input
            type="text"
            required
            placeholder="Document Reference / Policy Number"
            value={docForm.document_reference}
            onChange={(e) => setDocForm({ ...docForm, document_reference: e.target.value })}
            className="w-full rounded-xl border border-[#E6E4DD] bg-[#F8F7F4] px-3 py-2 text-sm"
          />
          <button type="submit" disabled={vehicles.length === 0} className="w-full rounded-xl bg-[#18181B] py-2.5 text-sm font-bold text-white disabled:opacity-50">
            Submit Document
          </button>
        </form>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {vehicles.map((v) => (
          <div key={v.id} className="rounded-2xl border border-[#E6E4DD] bg-white p-5 shadow-soft">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Car className="h-4 w-4 text-[#0F766E]" />
                <span className="font-display text-sm font-bold text-[#18181B]">{v.make_model}</span>
              </div>
              <span
                className={`rounded-full px-2.5 py-0.5 font-mono text-[10px] font-bold uppercase ${
                  v.is_verified ? 'bg-emerald-50 text-emerald-800' : 'bg-amber-50 text-amber-900'
                }`}
              >
                {v.is_verified ? 'Verified' : 'Pending'}
              </span>
            </div>
            <p className="mt-1 font-mono text-xs text-slate-600">
              {v.registration_number} • {v.vehicle_type.toUpperCase()} • {v.seating_capacity} seats
            </p>
            <div className="mt-3 space-y-1">
              {v.documents?.map((d) => (
                <div key={d.id} className="flex justify-between rounded-lg bg-[#F8F7F4] px-2.5 py-1.5 text-[11px]">
                  <span><b>{d.document_type.toUpperCase()}:</b> {d.document_reference}</span>
                  <span className="font-mono font-bold uppercase text-slate-600">{d.verification_status}</span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
