// Build fixture for P0-02 only. The application/API connection belongs to P0-03.
import React from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { Alert } from 'antd';

createRoot(document.getElementById('root')!).render(
  <React.StrictMode><BrowserRouter>
    <Alert type="success" message="Kiểm tra build môi trường P0-02" />
  </BrowserRouter></React.StrictMode>,
);
