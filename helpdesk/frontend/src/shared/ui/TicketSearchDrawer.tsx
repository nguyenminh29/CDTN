import { useState } from 'react';
import { Button, Drawer } from 'antd';
import type { ApiClient } from '../api/client';
import ResolvedTicketSearch from './ResolvedTicketSearch';
import Icon from './Icon';

export default function TicketSearchDrawer({ client, teamHistory = false }: { client: ApiClient; teamHistory?: boolean }) {
  const [open, setOpen] = useState(false);
  return <>
    <Button icon={<Icon name="search" size={18} />} onClick={() => setOpen(true)}>Tra cứu cách sửa</Button>
    <Drawer title="Tra cứu cách sửa" placement="right" width="min(720px, 100vw)" open={open} onClose={() => setOpen(false)}>
      {open && <ResolvedTicketSearch client={client} teamHistory={teamHistory} />}
    </Drawer>
  </>;
}
