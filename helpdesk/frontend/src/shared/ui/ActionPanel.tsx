import { useId, useState, type ReactNode } from 'react';
import { Button } from 'antd';

// Keep mounted inputs and pending commands intact when users collapse a form.
export default function ActionPanel({ label, children, forceOpen = false }: {
  label: string; children: ReactNode; forceOpen?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const id = useId();
  const visible = open || forceOpen;
  return <div className="action-panel">
    <Button htmlType="button" aria-expanded={visible} aria-controls={id} disabled={forceOpen}
      onClick={() => setOpen(value => !value)}>{visible ? 'Thu gọn' : label}</Button>
    <div id={id} hidden={!visible} style={{ display: visible ? 'block' : 'none', marginTop: 16 }}>{children}</div>
  </div>;
}
