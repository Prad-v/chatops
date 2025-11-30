/** Main chat/request page. */
import { useState } from 'react';
import {
  Box,
  Grid,
  Paper,
  Typography,
  Button,
  AppBar,
  Toolbar,
  Container,
  IconButton,
} from '@mui/material';
import BugReportIcon from '@mui/icons-material/BugReport';
import { useNavigate } from 'react-router-dom';
import ChatPanel from '../components/ChatPanel';
import ManifestViewer from '../components/ManifestViewer';
import RequestDetail from '../components/RequestDetail';
import ADKDebugPanel from '../components/ADKDebugPanel';
import { useServiceAccount, useCreateServiceAccount } from '../hooks/useServiceAccounts';
import type { ManifestResponse } from '../types/api';

export default function ChatPage() {
  const navigate = useNavigate();
  const [requestId, setRequestId] = useState<number | null>(null);
  const [manifests] = useState<ManifestResponse | null>(null);
  const [debugOpen, setDebugOpen] = useState(false);
  const { data: request } = useServiceAccount(requestId || 0);
  const createMutation = useCreateServiceAccount();

  const handleNewRequest = async () => {
    try {
      // Create a new request (with default values - in production, use a form)
      const newRequest = await createMutation.mutateAsync({
        requester_id: 1, // TODO: Get from auth context
        cluster_id: 1, // TODO: Get from selection
        environment: 'dev',
        namespace: 'default',
        service_account_name: 'new-service-account',
      });
      setRequestId(newRequest.id);
    } catch (error) {
      console.error('Error creating request:', error);
    }
  };

  const handleConfirm = () => {
    // Refresh request data to get manifests
    if (requestId) {
      // The confirm mutation will update the request
      // In a real app, we'd refetch here
    }
  };

  return (
    <Box sx={{ flexGrow: 1 }}>
      <AppBar position="static">
        <Toolbar>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            ChatOps - Service Account Manager
          </Typography>
          <Button color="inherit" onClick={() => navigate('/audit')}>
            Audit
          </Button>
          <Button color="inherit" onClick={() => navigate('/config')}>
            Config
          </Button>
          <IconButton
            color="inherit"
            onClick={() => setDebugOpen(true)}
            sx={{ ml: 1 }}
            title="Open ADK Debug Interface"
          >
            <BugReportIcon />
          </IconButton>
        </Toolbar>
      </AppBar>

      <Container maxWidth="xl" sx={{ mt: 4, mb: 4 }}>
        {!requestId ? (
          <Paper sx={{ p: 4, textAlign: 'center' }}>
            <Typography variant="h5" gutterBottom>
              Start a New Service Account Request
            </Typography>
            <Button variant="contained" onClick={handleNewRequest} sx={{ mt: 2 }}>
              Create New Request
            </Button>
          </Paper>
        ) : (
          <Grid container spacing={3}>
            <Grid item xs={12} md={4}>
              <Paper sx={{ p: 2, mb: 2, height: 'calc(100vh - 200px)' }}>
                <Typography variant="h6" gutterBottom>
                  Chat with SRE Bot
                </Typography>
                <ChatPanel
                  requestId={requestId}
                  onMessageReceived={(message) => {
                    // Handle message received
                    console.log('Message received:', message);
                  }}
                />
              </Paper>
            </Grid>
            <Grid item xs={12} md={8}>
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                {request && (
                  <RequestDetail request={request} onConfirm={handleConfirm} />
                )}
                <Paper sx={{ p: 2 }}>
                  <Typography variant="h6" gutterBottom>
                    Generated Manifests
                  </Typography>
                  <ManifestViewer manifests={manifests} />
                </Paper>
              </Box>
            </Grid>
          </Grid>
        )}
      </Container>

      {/* ADK Debug Panel */}
      <ADKDebugPanel
        open={debugOpen}
        onClose={() => setDebugOpen(false)}
        requestId={requestId}
      />
    </Box>
  );
}

