import { createRoot } from 'react-dom/client';
import { ConfigProvider } from 'antd';
import viVN from 'antd/locale/vi_VN';
import App from './App';
import './styles.css';

createRoot(document.getElementById('root')!).render(
  <ConfigProvider locale={viVN} theme={{
    token: { colorPrimary: '#2563eb', colorText: '#172b4d', colorTextSecondary: '#66758c',
      colorBgLayout: '#f5f7fb', colorBorderSecondary: '#e5ebf3', borderRadius: 8,
      fontFamily: "'Segoe UI', Arial, sans-serif", fontSize: 14, controlHeight: 38 },
    components: { Button: { primaryShadow: 'none' }, Card: { borderRadiusLG: 12 },
      Table: { headerBg: '#f5f7fb', headerColor: '#66758c', cellPaddingBlock: 20 },
      Form: { labelColor: '#344969', verticalLabelPadding: '0 0 8px' } },
  }}><App /></ConfigProvider>,
);
