/** Chat panel component for SRE bot interaction. */
import { useState } from 'react';
import {
  Box,
  Paper,
  TextField,
  Button,
  List,
  ListItem,
  Typography,
  CircularProgress,
} from '@mui/material';
import SendIcon from '@mui/icons-material/Send';
import { useChatMessage } from '../hooks/useServiceAccounts';

/**
 * Parse message content and extract YAML code blocks for proper formatting
 */
function parseMessageContent(content: string): React.ReactNode[] {
  const parts: React.ReactNode[] = [];
  const codeBlockRegex = /```(\w+)?\n([\s\S]*?)```/g;
  let lastIndex = 0;
  let match;

  // First, find all code blocks (including yaml)
  const blocks: Array<{ start: number; end: number; lang: string; content: string }> = [];
  
  while ((match = codeBlockRegex.exec(content)) !== null) {
    blocks.push({
      start: match.index,
      end: match.index + match[0].length,
      lang: match[1] || 'text',
      content: match[2],
    });
  }

  // Process content with code blocks
  if (blocks.length === 0) {
    // No code blocks, return plain text
    return [<Typography key="text" variant="body2" component="span" sx={{ whiteSpace: 'pre-wrap' }}>{content}</Typography>];
  }

  blocks.forEach((block, idx) => {
    // Add text before block
    if (block.start > lastIndex) {
      const textContent = content.substring(lastIndex, block.start);
      if (textContent.trim()) {
        parts.push(
          <Typography key={`text-${idx}`} variant="body2" component="span" sx={{ whiteSpace: 'pre-wrap' }}>
            {textContent}
          </Typography>
        );
      }
    }

    // Add code block
    parts.push(
      <Box
        key={`code-${idx}`}
        component="pre"
        sx={{
          bgcolor: 'grey.900',
          color: 'grey.100',
          p: 1.5,
          borderRadius: 1,
          overflow: 'auto',
          fontSize: '0.875rem',
          fontFamily: 'monospace',
          my: 1,
          border: '1px solid',
          borderColor: 'grey.700',
        }}
      >
        <code style={{ whiteSpace: 'pre', display: 'block' }}>{block.content}</code>
      </Box>
    );

    lastIndex = block.end;
  });

  // Add remaining text after last block
  if (lastIndex < content.length) {
    const textContent = content.substring(lastIndex);
    if (textContent.trim()) {
      parts.push(
        <Typography key="text-end" variant="body2" component="span" sx={{ whiteSpace: 'pre-wrap' }}>
          {textContent}
        </Typography>
      );
    }
  }

  return parts.length > 0 ? parts : [<Typography key="empty" variant="body2">{content}</Typography>];
}

interface Message {
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

interface ChatPanelProps {
  requestId: number | null;
  onMessageReceived?: (message: string) => void;
}

export default function ChatPanel({ requestId, onMessageReceived }: ChatPanelProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const chatMutation = useChatMessage();

  const handleSend = async () => {
    if (!input.trim() || !requestId) return;

    const userMessage: Message = {
      role: 'user',
      content: input,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');

    try {
      const response = await chatMutation.mutateAsync({
        requestId,
        message: input,
      });

      const assistantMessage: Message = {
        role: 'assistant',
        content: response.message,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, assistantMessage]);
      
      if (onMessageReceived) {
        onMessageReceived(response.message);
      }
    } catch (error) {
      console.error('Chat error:', error);
    }
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <Paper sx={{ flex: 1, overflow: 'auto', p: 2, mb: 2 }}>
        <List>
          {messages.map((msg, idx) => (
            <ListItem
              key={idx}
              sx={{
                flexDirection: 'column',
                alignItems: msg.role === 'user' ? 'flex-end' : 'flex-start',
                mb: 1,
              }}
            >
              <Typography
                variant="caption"
                color="text.secondary"
                sx={{ mb: 0.5 }}
              >
                {msg.role === 'user' ? 'You' : 'SRE Bot'}
              </Typography>
              <Paper
                sx={{
                  p: 1.5,
                  bgcolor: msg.role === 'user' ? 'primary.light' : 'grey.200',
                  color: msg.role === 'user' ? 'white' : 'text.primary',
                  maxWidth: '70%',
                }}
              >
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
                  {parseMessageContent(msg.content)}
                </Box>
              </Paper>
            </ListItem>
          ))}
          {chatMutation.isPending && (
            <ListItem>
              <CircularProgress size={20} />
            </ListItem>
          )}
        </List>
      </Paper>
      <Box sx={{ display: 'flex', gap: 1 }}>
        <TextField
          fullWidth
          size="small"
          placeholder="Type your message..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              handleSend();
            }
          }}
          disabled={!requestId || chatMutation.isPending}
        />
        <Button
          variant="contained"
          endIcon={<SendIcon />}
          onClick={handleSend}
          disabled={!requestId || !input.trim() || chatMutation.isPending}
        >
          Send
        </Button>
      </Box>
    </Box>
  );
}

