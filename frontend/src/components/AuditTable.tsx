/** Audit history table component. */
import {
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Typography,
  Chip,
} from '@mui/material';
import type { AuditRecord } from '../types/api';

interface AuditTableProps {
  records: AuditRecord[];
  loading?: boolean;
}

export default function AuditTable({ records, loading }: AuditTableProps) {
  if (loading) {
    return <Typography>Loading audit records...</Typography>;
  }

  if (records.length === 0) {
    return <Typography>No audit records found.</Typography>;
  }

  return (
    <TableContainer component={Paper}>
      <Table>
        <TableHead>
          <TableRow>
            <TableCell>ID</TableCell>
            <TableCell>Request ID</TableCell>
            <TableCell>Event Type</TableCell>
            <TableCell>Created At</TableCell>
            <TableCell>Details</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {records.map((record) => (
            <TableRow key={record.id}>
              <TableCell>{record.id}</TableCell>
              <TableCell>{record.service_account_request_id}</TableCell>
              <TableCell>
                <Chip label={record.event_type} size="small" />
              </TableCell>
              <TableCell>{new Date(record.created_at).toLocaleString()}</TableCell>
              <TableCell>
                {record.payload ? (
                  <Typography variant="body2" sx={{ fontFamily: 'monospace', fontSize: '0.75rem' }}>
                    {JSON.stringify(record.payload, null, 2)}
                  </Typography>
                ) : (
                  '-'
                )}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
}

