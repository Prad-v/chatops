/** Admin configuration page. */
import {
  Box,
  AppBar,
  Toolbar,
  Typography,
  Button,
  Container,
} from '@mui/material';
import { useNavigate } from 'react-router-dom';
import ConfigPageComponent from '../components/ConfigPage';

export default function ConfigPage() {
  const navigate = useNavigate();

  return (
    <Box sx={{ flexGrow: 1 }}>
      <AppBar position="static">
        <Toolbar>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            Configuration
          </Typography>
          <Button color="inherit" onClick={() => navigate('/')}>
            Chat
          </Button>
          <Button color="inherit" onClick={() => navigate('/audit')}>
            Audit
          </Button>
        </Toolbar>
      </AppBar>

      <Container maxWidth="xl" sx={{ mt: 4, mb: 4 }}>
        <ConfigPageComponent />
      </Container>
    </Box>
  );
}

