/** Admin configuration page component. */
import { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Typography,
  Tabs,
  Tab,
  Button,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Switch,
  FormControlLabel,
  Alert,
} from '@mui/material';
import { apiClient } from '../services/apiClient';
import type { PolicyRule, ClusterConfig, LLMConfig, LLMConfigFull, ModelInfo, ListModelsRequest, ListModelsResponse } from '../types/api';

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
      id={`config-tabpanel-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

export default function ConfigPage() {
  const [tabValue, setTabValue] = useState(0);
  const [policyForm, setPolicyForm] = useState<Partial<PolicyRule>>({});
  const [clusterForm, setClusterForm] = useState<Partial<ClusterConfig>>({});
  const [llmForm, setLlmForm] = useState<Partial<LLMConfigFull>>({
    provider: 'openai',
    model_name: 'gpt-4',
    is_active: true,
  });
  const [llmConfigs, setLlmConfigs] = useState<LLMConfigFull[]>([]);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [availableModels, setAvailableModels] = useState<ModelInfo[]>([]);
  const [loadingModels, setLoadingModels] = useState(false);
  const [apiKeyValid, setApiKeyValid] = useState<boolean | null>(null);

  useEffect(() => {
    loadLLMConfigs();
  }, []);

  const loadLLMConfigs = async () => {
    try {
      const configs = await apiClient.get<LLMConfig[]>('/api/llm-configs');
      // Convert to LLMConfigFull format (api_key will be undefined for list view)
      const configsWithKey = configs.map(c => ({
        ...c,
        api_key: undefined as string | undefined,
      }));
      setLlmConfigs(configsWithKey as LLMConfigFull[]);
      // Load active config if exists - fetch full details if needed
      const activeConfig = configs.find(c => c.is_active);
      if (activeConfig) {
        // Fetch full config with API key for editing
        try {
          const fullConfig = await apiClient.get<LLMConfigFull>(`/api/llm-configs/${activeConfig.id}`);
          setLlmForm(fullConfig);
        } catch (error) {
          // If fetching full config fails, use the basic config
          setLlmForm({ ...activeConfig, api_key: undefined });
        }
      }
    } catch (error) {
      console.error('Error loading LLM configs:', error);
    }
  };

  const handleTabChange = (_event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
    setMessage(null);
  };

  const handleCreatePolicy = async () => {
    try {
      await apiClient.post('/api/policies', policyForm);
      alert('Policy created successfully');
      setPolicyForm({});
    } catch (error) {
      console.error('Error creating policy:', error);
      alert('Failed to create policy');
    }
  };

  const handleCreateCluster = async () => {
    try {
      await apiClient.post('/api/clusters', clusterForm);
      setMessage({ type: 'success', text: 'Cluster config created successfully' });
      setClusterForm({});
    } catch (error) {
      console.error('Error creating cluster:', error);
      setMessage({ type: 'error', text: 'Failed to create cluster config' });
    }
  };

  const handleCreateLLMConfig = async () => {
    try {
      if (!llmForm.api_key) {
        setMessage({ type: 'error', text: 'API key is required' });
        return;
      }
      await apiClient.post('/api/llm-configs', llmForm);
      setMessage({ type: 'success', text: 'LLM config created successfully' });
      setLlmForm({ provider: 'openai', model_name: 'gpt-4', is_active: true });
      loadLLMConfigs();
    } catch (error) {
      console.error('Error creating LLM config:', error);
      setMessage({ type: 'error', text: 'Failed to create LLM config' });
    }
  };

  const handleUpdateLLMConfig = async (id: number) => {
    try {
      await apiClient.put(`/api/llm-configs/${id}`, llmForm);
      setMessage({ type: 'success', text: 'LLM config updated successfully' });
      loadLLMConfigs();
    } catch (error) {
      console.error('Error updating LLM config:', error);
      setMessage({ type: 'error', text: 'Failed to update LLM config' });
    }
  };

  const handleFetchModels = async () => {
    if (!llmForm.api_key || !llmForm.provider) {
      setMessage({ type: 'error', text: 'Please provide both provider and API key' });
      return;
    }

    setLoadingModels(true);
    setApiKeyValid(null);
    setAvailableModels([]);
    setMessage(null);

    try {
      const request: ListModelsRequest = {
        provider: llmForm.provider,
        api_key: llmForm.api_key,
      };
      const response = await apiClient.post<ListModelsResponse>('/api/llm-configs/list-models', request);
      
      setAvailableModels(response.models);
      setApiKeyValid(response.api_key_valid);
      
      if (response.api_key_valid) {
        setMessage({ type: 'success', text: `Found ${response.models.length} available models` });
        // Auto-select first model if none selected
        if (!llmForm.model_name && response.models.length > 0) {
          setLlmForm({ ...llmForm, model_name: response.models[0].id });
        }
      } else {
        setMessage({ type: 'error', text: 'Invalid API key. Please check your API key and try again.' });
      }
    } catch (error: any) {
      console.error('Error fetching models:', error);
      setMessage({ type: 'error', text: error.response?.data?.detail || 'Failed to fetch models' });
      setApiKeyValid(false);
    } finally {
      setLoadingModels(false);
    }
  };

  const handleApiKeyChange = (value: string) => {
    setLlmForm({ ...llmForm, api_key: value });
    setApiKeyValid(null);
    setAvailableModels([]);
  };

  const handleProviderChange = (value: string) => {
    setLlmForm({ ...llmForm, provider: value, model_name: '' });
    setApiKeyValid(null);
    setAvailableModels([]);
  };

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" gutterBottom>
        Configuration
      </Typography>

      <Paper>
        <Tabs value={tabValue} onChange={handleTabChange}>
          <Tab label="Policy Rules" />
          <Tab label="Cluster Configs" />
          <Tab label="LLM Settings" />
        </Tabs>

        {message && (
          <Alert severity={message.type} onClose={() => setMessage(null)} sx={{ m: 2 }}>
            {message.text}
          </Alert>
        )}

        <TabPanel value={tabValue} index={0}>
          <Typography variant="h6" gutterBottom>
            Create Policy Rule
          </Typography>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 600 }}>
            <TextField
              label="Name"
              value={policyForm.name || ''}
              onChange={(e) => setPolicyForm({ ...policyForm, name: e.target.value })}
            />
            <TextField
              label="Description"
              multiline
              rows={3}
              value={policyForm.description || ''}
              onChange={(e) => setPolicyForm({ ...policyForm, description: e.target.value })}
            />
            <FormControl>
              <InputLabel>Scope</InputLabel>
              <Select
                value={policyForm.scope || ''}
                onChange={(e) => setPolicyForm({ ...policyForm, scope: e.target.value })}
              >
                <MenuItem value="namespace">Namespace</MenuItem>
                <MenuItem value="cluster">Cluster</MenuItem>
              </Select>
            </FormControl>
            <FormControl>
              <InputLabel>Enforcement Mode</InputLabel>
              <Select
                value={policyForm.enforcement_mode || 'warn'}
                onChange={(e) => setPolicyForm({ ...policyForm, enforcement_mode: e.target.value })}
              >
                <MenuItem value="warn">Warn</MenuItem>
                <MenuItem value="block">Block</MenuItem>
              </Select>
            </FormControl>
            <Button variant="contained" onClick={handleCreatePolicy}>
              Create Policy
            </Button>
          </Box>
        </TabPanel>

        <TabPanel value={tabValue} index={1}>
          <Typography variant="h6" gutterBottom>
            Create Cluster Config
          </Typography>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 600 }}>
            <TextField
              label="Name"
              value={clusterForm.name || ''}
              onChange={(e) => setClusterForm({ ...clusterForm, name: e.target.value })}
            />
            <TextField
              label="Description"
              multiline
              rows={3}
              value={clusterForm.description || ''}
              onChange={(e) => setClusterForm({ ...clusterForm, description: e.target.value })}
            />
            <FormControl>
              <InputLabel>Environment</InputLabel>
              <Select
                value={clusterForm.environment || ''}
                onChange={(e) => setClusterForm({ ...clusterForm, environment: e.target.value })}
              >
                <MenuItem value="dev">Dev</MenuItem>
                <MenuItem value="stage">Stage</MenuItem>
                <MenuItem value="prod">Prod</MenuItem>
              </Select>
            </FormControl>
            <TextField
              label="Kube Context Name"
              value={clusterForm.kube_context_name || ''}
              onChange={(e) => setClusterForm({ ...clusterForm, kube_context_name: e.target.value })}
            />
            <Button variant="contained" onClick={handleCreateCluster}>
              Create Cluster Config
            </Button>
          </Box>
        </TabPanel>

        <TabPanel value={tabValue} index={2}>
          <Typography variant="h6" gutterBottom>
            LLM Settings
          </Typography>
          
          {llmConfigs.length > 0 && (
            <Box sx={{ mb: 3 }}>
              <Typography variant="subtitle2" gutterBottom>
                Existing Configurations:
              </Typography>
              {llmConfigs.map((config) => (
                <Paper key={config.id} sx={{ p: 2, mb: 1 }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <Box>
                      <Typography variant="body1">
                        {config.provider} - {config.model_name}
                        {config.is_active && <strong> (Active)</strong>}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        API Key: {config.api_key ? `${config.api_key.substring(0, 8)}...` : 'Not set'}
                      </Typography>
                    </Box>
                    <Button
                      size="small"
                      onClick={async () => {
                        // Fetch full config with API key for editing
                        try {
                          const fullConfig = await apiClient.get<LLMConfigFull>(`/api/llm-configs/${config.id}`);
                          setLlmForm(fullConfig);
                        } catch (error) {
                          console.error('Error loading config details:', error);
                          setMessage({ type: 'error', text: 'Failed to load config details' });
                        }
                      }}
                    >
                      Edit
                    </Button>
                  </Box>
                </Paper>
              ))}
            </Box>
          )}

          <Typography variant="subtitle2" gutterBottom>
            {llmForm.id ? 'Update' : 'Create'} LLM Configuration
          </Typography>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 600 }}>
            <FormControl>
              <InputLabel>Provider</InputLabel>
              <Select
                value={llmForm.provider || 'openai'}
                onChange={(e) => handleProviderChange(e.target.value)}
              >
                <MenuItem value="openai">OpenAI</MenuItem>
                <MenuItem value="anthropic">Anthropic</MenuItem>
                <MenuItem value="google">Google</MenuItem>
              </Select>
            </FormControl>
            <Box sx={{ display: 'flex', gap: 1, alignItems: 'flex-start' }}>
              <TextField
                label="API Key"
                type="password"
                value={llmForm.api_key || ''}
                onChange={(e) => handleApiKeyChange(e.target.value)}
                required
                helperText={
                  apiKeyValid === false
                    ? "Invalid API key. Please check and try again."
                    : apiKeyValid === true
                    ? "API key is valid"
                    : "Enter your LLM provider API key"
                }
                error={apiKeyValid === false}
                sx={{ flex: 1 }}
              />
              <Button
                variant="outlined"
                onClick={handleFetchModels}
                disabled={!llmForm.api_key || !llmForm.provider || loadingModels}
                sx={{ mt: 1 }}
              >
                {loadingModels ? 'Loading...' : 'Fetch Models'}
              </Button>
            </Box>
            {availableModels.length > 0 ? (
              <FormControl>
                <InputLabel>Model Name</InputLabel>
                <Select
                  value={llmForm.model_name || ''}
                  onChange={(e) => setLlmForm({ ...llmForm, model_name: e.target.value })}
                  label="Model Name"
                >
                  {availableModels.map((model) => (
                    <MenuItem key={model.id} value={model.id}>
                      {model.name} - {model.description}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            ) : (
              <TextField
                label="Model Name"
                value={llmForm.model_name || ''}
                onChange={(e) => setLlmForm({ ...llmForm, model_name: e.target.value })}
                helperText="Enter model name or click 'Fetch Models' to retrieve available models"
              />
            )}
            <FormControlLabel
              control={
                <Switch
                  checked={llmForm.is_active || false}
                  onChange={(e) => setLlmForm({ ...llmForm, is_active: e.target.checked })}
                />
              }
              label="Set as Active Configuration"
            />
            <Box sx={{ display: 'flex', gap: 1 }}>
              {llmForm.id ? (
                <Button variant="contained" onClick={() => handleUpdateLLMConfig(llmForm.id!)}>
                  Update Configuration
                </Button>
              ) : (
                <Button variant="contained" onClick={handleCreateLLMConfig}>
                  Create Configuration
                </Button>
              )}
              {llmForm.id && (
                <Button
                  variant="outlined"
                  onClick={() => {
                    setLlmForm({ provider: 'openai', model_name: 'gpt-4', is_active: true });
                    setMessage(null);
                  }}
                >
                  Clear Form
                </Button>
              )}
            </Box>
          </Box>
        </TabPanel>
      </Paper>
    </Box>
  );
}

