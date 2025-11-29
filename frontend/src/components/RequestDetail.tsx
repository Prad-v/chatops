/** Detailed request view component. */
import {
  Box,
  Paper,
  Typography,
  Button,
  Chip,
  Grid,
  Divider,
} from '@mui/material';
import { useConfirmRequest, useApplyManifests } from '../hooks/useServiceAccounts';
import type { ServiceAccountRequest } from '../types/api';

interface RequestDetailProps {
  request: ServiceAccountRequest;
  onConfirm?: () => void;
}

export default function RequestDetail({ request, onConfirm }: RequestDetailProps) {
  const confirmMutation = useConfirmRequest();
  const applyMutation = useApplyManifests();

  const handleConfirm = async () => {
    try {
      await confirmMutation.mutateAsync(request.id);
      if (onConfirm) {
        onConfirm();
      }
    } catch (error) {
      console.error('Confirm error:', error);
    }
  };

  const handleDryRun = async () => {
    try {
      await applyMutation.mutateAsync({
        requestId: request.id,
        clusterId: 'default', // TODO: Get from cluster config
        dryRun: true,
      });
    } catch (error) {
      console.error('Dry-run error:', error);
    }
  };

  const handleApply = async () => {
    try {
      await applyMutation.mutateAsync({
        requestId: request.id,
        clusterId: 'default', // TODO: Get from cluster config
        dryRun: false,
      });
    } catch (error) {
      console.error('Apply error:', error);
    }
  };

  return (
    <Paper sx={{ p: 3 }}>
      <Typography variant="h6" gutterBottom>
        Request Details
      </Typography>
      <Divider sx={{ mb: 2 }} />
      
      <Grid container spacing={2}>
        <Grid item xs={12} sm={6}>
          <Typography variant="body2" color="text.secondary">
            Service Account Name
          </Typography>
          <Typography variant="body1">{request.service_account_name}</Typography>
        </Grid>
        <Grid item xs={12} sm={6}>
          <Typography variant="body2" color="text.secondary">
            Namespace
          </Typography>
          <Typography variant="body1">{request.namespace}</Typography>
        </Grid>
        <Grid item xs={12} sm={6}>
          <Typography variant="body2" color="text.secondary">
            Environment
          </Typography>
          <Chip label={request.environment} size="small" />
        </Grid>
        <Grid item xs={12} sm={6}>
          <Typography variant="body2" color="text.secondary">
            Status
          </Typography>
          <Chip label={request.status} size="small" color="primary" />
        </Grid>
        {request.ticket_id && (
          <Grid item xs={12} sm={6}>
            <Typography variant="body2" color="text.secondary">
              Ticket ID
            </Typography>
            <Typography variant="body1">{request.ticket_id}</Typography>
          </Grid>
        )}
      </Grid>

      <Divider sx={{ my: 2 }} />

      <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
        {request.status === 'awaiting_confirmation' && (
          <Button
            variant="contained"
            onClick={handleConfirm}
            disabled={confirmMutation.isPending}
          >
            Confirm & Generate Manifests
          </Button>
        )}
        {request.status === 'completed' && (
          <>
            <Button
              variant="outlined"
              onClick={handleDryRun}
              disabled={applyMutation.isPending}
            >
              Dry-run in Cluster
            </Button>
            <Button
              variant="contained"
              color="success"
              onClick={handleApply}
              disabled={applyMutation.isPending}
            >
              Apply to Cluster
            </Button>
          </>
        )}
      </Box>
    </Paper>
  );
}

