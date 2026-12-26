import Icon from './Icon';

export default function TicketHeading({ code, title }: { code: string; title: string }) {
  return <span className="ticket-heading"><span className="ticket-icon-tile"><Icon name="ticket" size={21} /></span>
    <span className="ticket-heading-copy"><small>{code}</small><strong>{title}</strong></span>
  </span>;
}
