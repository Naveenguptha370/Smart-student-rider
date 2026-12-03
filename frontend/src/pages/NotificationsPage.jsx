import React, { useEffect, useState } from 'react';
import api from '../services/api';
import NotificationCenter from '../components/NotificationCenter';

export default function NotificationsPage() {
  const [items, setItems] = useState([]);

  const loadNotifications = () => {
    api.get('/api/notifications').then((res) => setItems(res.data)).catch(() => {});
  };

  useEffect(() => {
    loadNotifications();
  }, []);

  const markRead = async (id) => {
    await api.put(`/api/notifications/${id}/read`);
    loadNotifications();
  };

  const markAllRead = async () => {
    await api.put('/api/notifications/read-all');
    loadNotifications();
  };

  return (
    <div className="mx-auto max-w-4xl">
      <NotificationCenter items={items} onMarkRead={markRead} onMarkAllRead={markAllRead} />
    </div>
  );
}
