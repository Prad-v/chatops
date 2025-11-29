/** Audit and requests list page. */
import {
  Box,
  Container,
  Typography,
  AppBar,
  Toolbar,
  Button,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
} from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { useServiceAccounts } from '../hooks/useServiceAccounts';

export default function AuditPage() {
  const navigate = useNavigate();
  const { data: requests, isLoading } = useServiceAccounts();

  return (
    <Box sx={{ flexGrow: 1 }}>
      <AppBar position="static">
        <Toolbar>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            Audit & Requests
          </Typography>
          <Button color="inherit" onClick={() => navigate('/')}>
            Chat
          </Button>
          <Button color="inherit" onClick={() => navigate('/config')}>
            Config
          </Button>
        </Toolbar>
      </AppBar>

      <Container maxWidth="xl" sx={{ mt: 4, mb: 4 }}>
        <Typography variant="h4" gutterBottom>
          Service Account Requests
        </Typography>

        {isLoading ? (
          <Typography>Loading...</Typography>
        ) : (
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>ID</TableCell>
                  <TableCell>Service Account Name</TableCell>
                  <TableCell>Namespace</TableCell>
                  <TableCell>Environment</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Created At</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {requests?.map((request) => (
                  <TableRow
                    key={request.id}
                    hover
                    onClick={() => navigate(`/?requestId=${request.id}`)}
                    sx={{ cursor: 'pointer' }}
                  >
                    <TableCell>{request.id}</TableCell>
                    <TableCell>{request.service_account_name}</TableCell>
                    <TableCell>{request.namespace}</TableCell>
                    <TableCell>
                      <Chip label={request.environment} size="small" />
                    </TableCell>
                    <TableCell>
                      <Chip label={request.status} size="small" color="primary" />
                    </TableCell>
                    <TableCell>
                      {new Date(request.created_at).toLocaleString()}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Container>
    </Box>
  );
}

