/** ADK Debug Panel Component */
import { useState, useEffect } from 'react';
import {
  Box,
  Drawer,
  Typography,
  Tabs,
  Tab,
  List,
  ListItem,
  ListItemText,
  Paper,
  Chip,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  IconButton,
} from '@mui/material';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import CloseIcon from '@mui/icons-material/Close';
import BugReportIcon from '@mui/icons-material/BugReport';
import { apiClient } from '../services/apiClient';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;
  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`adk-tabpanel-${index}`}
      aria-labelledby={`adk-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 2 }}>{children}</Box>}
    </div>
  );
}

interface Invocation {
  id: string;
  timestamp: string;
  agent: string;
  input: string;
  output?: string;
  status: 'running' | 'completed' | 'error';
  tool_calls?: Array<{
    name: string;
    input: any;
    output?: any;
    status: string;
  }>;
}

interface ADKDebugPanelProps {
  open: boolean;
  onClose: () => void;
  requestId: number | null;
}

export default function ADKDebugPanel({ open, onClose, requestId }: ADKDebugPanelProps) {
  const [tabValue, setTabValue] = useState(0);
  const [invocations, setInvocations] = useState<Invocation[]>([]);
  const [events, setEvents] = useState<any[]>([]);
  const [state, setState] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (open && requestId) {
      loadDebugData();
    }
  }, [open, requestId]);

  const loadDebugData = async () => {
    if (!requestId) return;
    
    setLoading(true);
    try {
      // Load traces/invocations
      const tracesResponse = await apiClient.get(`/api/debug/traces/${requestId}`) as { data: { invocations: Invocation[] } };
      setInvocations(tracesResponse.data.invocations || []);

      // Load events
      const eventsResponse = await apiClient.get(`/api/debug/events/${requestId}`) as { data: { events: any[] } };
      setEvents(eventsResponse.data.events || []);

      // Load state
      const stateResponse = await apiClient.get(`/api/debug/state/${requestId}`) as { data: { state: any } };
      setState(stateResponse.data.state || null);
    } catch (error) {
      console.error('Error loading debug data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleTabChange = (_event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  return (
    <Drawer
      anchor="right"
      open={open}
      onClose={onClose}
      PaperProps={{
        sx: {
          width: { xs: '100%', sm: 600, md: 800 },
          bgcolor: 'background.default',
        },
      }}
    >
      <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
        {/* Header */}
        <Box
          sx={{
            p: 2,
            borderBottom: 1,
            borderColor: 'divider',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            bgcolor: 'grey.900',
            color: 'grey.100',
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <BugReportIcon />
            <Typography variant="h6">Agent Development Kit</Typography>
          </Box>
          <IconButton onClick={onClose} size="small" sx={{ color: 'grey.100' }}>
            <CloseIcon />
          </IconButton>
        </Box>

        {/* Tabs */}
        <Box sx={{ borderBottom: 1, borderColor: 'divider', bgcolor: 'grey.900' }}>
          <Tabs
            value={tabValue}
            onChange={handleTabChange}
            sx={{
              '& .MuiTab-root': {
                color: 'grey.400',
                '&.Mui-selected': {
                  color: 'grey.100',
                },
              },
              '& .MuiTabs-indicator': {
                backgroundColor: 'primary.main',
              },
            }}
          >
            <Tab label="Trace" />
            <Tab label="Events" />
            <Tab label="State" />
            <Tab label="Artifacts" />
            <Tab label="Sessions" />
          </Tabs>
        </Box>

        {/* Tab Content */}
        <Box sx={{ flex: 1, overflow: 'auto', bgcolor: 'grey.50' }}>
          {/* Trace Tab */}
          <TabPanel value={tabValue} index={0}>
            <Typography variant="subtitle2" sx={{ mb: 2, fontWeight: 'bold' }}>
              Invocations
            </Typography>
            {loading ? (
              <Typography>Loading...</Typography>
            ) : invocations.length === 0 ? (
              <Typography color="text.secondary">No invocations found</Typography>
            ) : (
              <List>
                {invocations.map((invocation, idx) => (
                  <Accordion key={invocation.id || idx} sx={{ mb: 1 }}>
                    <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, width: '100%' }}>
                        <Chip
                          label={invocation.status}
                          size="small"
                          color={
                            invocation.status === 'completed'
                              ? 'success'
                              : invocation.status === 'error'
                              ? 'error'
                              : 'default'
                          }
                        />
                        <Typography variant="body2" sx={{ flex: 1 }}>
                          {invocation.input?.substring(0, 50) || 'No input'}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {new Date(invocation.timestamp).toLocaleTimeString()}
                        </Typography>
                      </Box>
                    </AccordionSummary>
                    <AccordionDetails>
                      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                        <Box>
                          <Typography variant="subtitle2" gutterBottom>
                            Input:
                          </Typography>
                          <Paper sx={{ p: 1, bgcolor: 'grey.100', fontFamily: 'monospace', fontSize: '0.875rem' }}>
                            {typeof invocation.input === 'string'
                              ? invocation.input
                              : JSON.stringify(invocation.input, null, 2)}
                          </Paper>
                        </Box>
                        {invocation.output && (
                          <Box>
                            <Typography variant="subtitle2" gutterBottom>
                              Output:
                            </Typography>
                            <Paper sx={{ p: 1, bgcolor: 'grey.100', fontFamily: 'monospace', fontSize: '0.875rem' }}>
                              {typeof invocation.output === 'string'
                                ? invocation.output
                                : JSON.stringify(invocation.output, null, 2)}
                            </Paper>
                          </Box>
                        )}
                        {invocation.tool_calls && invocation.tool_calls.length > 0 && (
                          <Box>
                            <Typography variant="subtitle2" gutterBottom>
                              Tool Calls:
                            </Typography>
                            {invocation.tool_calls.map((tool, toolIdx) => (
                              <Accordion key={toolIdx} sx={{ mb: 1 }}>
                                <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                                    <Chip
                                      label={tool.status}
                                      size="small"
                                      color={tool.status === 'completed' ? 'success' : 'default'}
                                    />
                                    <Typography variant="body2">{tool.name}</Typography>
                                  </Box>
                                </AccordionSummary>
                                <AccordionDetails>
                                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                                    <Box>
                                      <Typography variant="caption" color="text.secondary">
                                        Input:
                                      </Typography>
                                      <Paper
                                        sx={{
                                          p: 1,
                                          bgcolor: 'grey.100',
                                          fontFamily: 'monospace',
                                          fontSize: '0.75rem',
                                        }}
                                      >
                                        {JSON.stringify(tool.input, null, 2)}
                                      </Paper>
                                    </Box>
                                    {tool.output && (
                                      <Box>
                                        <Typography variant="caption" color="text.secondary">
                                          Output:
                                        </Typography>
                                        <Paper
                                          sx={{
                                            p: 1,
                                            bgcolor: 'grey.100',
                                            fontFamily: 'monospace',
                                            fontSize: '0.75rem',
                                          }}
                                        >
                                          {JSON.stringify(tool.output, null, 2)}
                                        </Paper>
                                      </Box>
                                    )}
                                  </Box>
                                </AccordionDetails>
                              </Accordion>
                            ))}
                          </Box>
                        )}
                      </Box>
                    </AccordionDetails>
                  </Accordion>
                ))}
              </List>
            )}
          </TabPanel>

          {/* Events Tab */}
          <TabPanel value={tabValue} index={1}>
            <Typography variant="subtitle2" sx={{ mb: 2, fontWeight: 'bold' }}>
              Events
            </Typography>
            {events.length === 0 ? (
              <Typography color="text.secondary">No events found</Typography>
            ) : (
              <List>
                {events.map((event, idx) => (
                  <ListItem key={idx}>
                    <ListItemText
                      primary={event.type || 'Unknown Event'}
                      secondary={
                        <Box>
                          <Typography variant="caption" component="span">
                            {new Date(event.timestamp).toLocaleString()}
                          </Typography>
                          {event.message && (
                            <>
                              <br />
                              <Typography variant="body2" component="span">
                                {event.message}
                              </Typography>
                            </>
                          )}
                        </Box>
                      }
                    />
                  </ListItem>
                ))}
              </List>
            )}
          </TabPanel>

          {/* State Tab */}
          <TabPanel value={tabValue} index={2}>
            <Typography variant="subtitle2" sx={{ mb: 2, fontWeight: 'bold' }}>
              Agent State
            </Typography>
            {state ? (
              <Paper sx={{ p: 2, bgcolor: 'grey.100' }}>
                <pre style={{ margin: 0, fontFamily: 'monospace', fontSize: '0.875rem' }}>
                  {JSON.stringify(state, null, 2)}
                </pre>
              </Paper>
            ) : (
              <Typography color="text.secondary">No state available</Typography>
            )}
          </TabPanel>

          {/* Artifacts Tab */}
          <TabPanel value={tabValue} index={3}>
            <Typography variant="subtitle2" sx={{ mb: 2, fontWeight: 'bold' }}>
              Artifacts
            </Typography>
            <Typography color="text.secondary">No artifacts available</Typography>
          </TabPanel>

          {/* Sessions Tab */}
          <TabPanel value={tabValue} index={4}>
            <Typography variant="subtitle2" sx={{ mb: 2, fontWeight: 'bold' }}>
              Sessions
            </Typography>
            {requestId && (
              <Paper sx={{ p: 2 }}>
                <Typography variant="body2">
                  <strong>Request ID:</strong> {requestId}
                </Typography>
                <Typography variant="body2" sx={{ mt: 1 }}>
                  <strong>Session ID:</strong> {requestId}-session
                </Typography>
              </Paper>
            )}
          </TabPanel>
        </Box>
      </Box>
    </Drawer>
  );
}

