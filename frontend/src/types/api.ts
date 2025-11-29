/** TypeScript interfaces matching backend schemas. */

export interface ServiceAccountRequest {
  id: number;
  requester_id: number;
  cluster_id: number;
  environment: string;
  namespace: string;
  service_account_name: string;
  requested_permissions?: PermissionRule[];
  final_permissions?: PermissionRule[];
  status: string;
  ticket_id?: string;
  change_id?: string;
  justification?: string;
  created_at: string;
  updated_at: string;
}

export interface PermissionRule {
  apiGroup: string;
  resources: string[];
  verbs: string[];
}

export interface ChatMessageRequest {
  message: string;
}

export interface ChatMessageResponse {
  message: string;
  state: string;
  request_id: number;
  warnings?: string[];
  request_details?: any;
}

export interface ManifestResponse {
  sa_yaml: string;
  role_yaml?: string;
  rolebinding_yaml?: string;
  clusterrole_yaml?: string;
  clusterrolebinding_yaml?: string;
}

export interface AuditRecord {
  id: number;
  service_account_request_id: number;
  event_type: string;
  payload?: any;
  created_at: string;
}

export interface PolicyRule {
  id: number;
  name: string;
  description?: string;
  scope: string;
  env_restrictions?: any;
  sensitive_resources?: string[];
  enforcement_mode: string;
  created_at: string;
}

export interface ClusterConfig {
  id: number;
  name: string;
  environment: string;
  description?: string;
  kube_context_name?: string;
  kubeconfig_ref?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LLMConfig {
  id: number;
  provider: string;
  model_name: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LLMConfigFull {
  id: number;
  provider: string;
  api_key: string;
  model_name: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ModelInfo {
  id: string;
  name: string;
  description: string;
  provider: string;
}

export interface ListModelsRequest {
  provider: string;
  api_key: string;
}

export interface ListModelsResponse {
  models: ModelInfo[];
  provider: string;
  api_key_valid: boolean;
}

