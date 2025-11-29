/** YAML manifest viewer component with tabs. */
import { useState } from 'react';
import {
  Box,
  Tabs,
  Tab,
  Paper,
  Typography,
  TextField,
  Button,
} from '@mui/material';
import type { ManifestResponse } from '../types/api';

interface ManifestViewerProps {
  manifests: ManifestResponse | null;
  onSave?: (manifests: ManifestResponse) => void;
}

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
      id={`manifest-tabpanel-${index}`}
      aria-labelledby={`manifest-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

export default function ManifestViewer({ manifests, onSave }: ManifestViewerProps) {
  const [tabValue, setTabValue] = useState(0);
  const [editedManifests, setEditedManifests] = useState<ManifestResponse | null>(manifests);

  const handleTabChange = (_event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  const handleYamlChange = (field: keyof ManifestResponse, value: string) => {
    if (!editedManifests) return;
    setEditedManifests({
      ...editedManifests,
      [field]: value,
    });
  };

  const handleSave = () => {
    if (editedManifests && onSave) {
      onSave(editedManifests);
    }
  };

  if (!manifests && !editedManifests) {
    return (
      <Paper sx={{ p: 3 }}>
        <Typography variant="body2" color="text.secondary">
          No manifests generated yet. Complete the request workflow to generate manifests.
        </Typography>
      </Paper>
    );
  }

  const currentManifests = editedManifests || manifests;

  const tabs = [
    { label: 'ServiceAccount', value: currentManifests?.sa_yaml || '' },
    { label: 'Role', value: currentManifests?.role_yaml || '' },
    { label: 'RoleBinding', value: currentManifests?.rolebinding_yaml || '' },
    { label: 'ClusterRole', value: currentManifests?.clusterrole_yaml || '' },
    { label: 'ClusterRoleBinding', value: currentManifests?.clusterrolebinding_yaml || '' },
  ].filter((tab) => tab.value);

  return (
    <Box>
      <Box sx={{ borderBottom: 1, borderColor: 'divider', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Tabs value={tabValue} onChange={handleTabChange}>
          {tabs.map((tab, idx) => (
            <Tab key={idx} label={tab.label} />
          ))}
        </Tabs>
        {onSave && (
          <Button variant="outlined" size="small" onClick={handleSave} sx={{ mr: 2 }}>
            Save Changes
          </Button>
        )}
      </Box>
      {tabs.map((tab, idx) => (
        <TabPanel key={idx} value={tabValue} index={idx}>
          <TextField
            fullWidth
            multiline
            rows={20}
            value={tab.value}
            onChange={(e) => {
              const fieldMap: Record<number, keyof ManifestResponse> = {
                0: 'sa_yaml',
                1: 'role_yaml',
                2: 'rolebinding_yaml',
                3: 'clusterrole_yaml',
                4: 'clusterrolebinding_yaml',
              };
              handleYamlChange(fieldMap[idx], e.target.value);
            }}
            variant="outlined"
            sx={{ fontFamily: 'monospace', fontSize: '0.875rem' }}
          />
        </TabPanel>
      ))}
    </Box>
  );
}

