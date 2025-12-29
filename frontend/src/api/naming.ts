import api from './index'

export interface NamingTemplate {
  id: number
  name: string
  description: string
  template_type: 'file' | 'folder'
  rule: string
  is_system: boolean
  created_by?: number
  created_at?: string
}

export interface PackageStructure {
  id: number
  name: string
  description: string
  structure: StructureNode[]
  is_system: boolean
  created_by?: number
  created_at?: string
}

export interface StructureNode {
  type: 'file' | 'folder'
  rule?: string | null
  children?: StructureNode[]
}

export interface NamingVariable {
  name: string
  label: string
  description: string
}

export default {
  // 模板管理
  getTemplates(type?: 'file' | 'folder') {
    const params = type ? { type } : {}
    return api.get<NamingTemplate[]>('/naming-templates', { params })
  },
  
  createTemplate(data: Partial<NamingTemplate>) {
    return api.post<NamingTemplate>('/naming-templates', data)
  },
  
  updateTemplate(id: number, data: Partial<NamingTemplate>) {
    return api.put<NamingTemplate>(`/naming-templates/${id}`, data)
  },
  
  deleteTemplate(id: number) {
    return api.delete(`/naming-templates/${id}`)
  },
  
  // 变量
  getVariables() {
    return api.get<{ builtin: NamingVariable[], custom: NamingVariable[] }>('/naming-templates/variables')
  },
  
  // 预览
  preview(rule: string) {
    return api.post<{ preview: string, sample_data: Record<string, string> }>('/naming-templates/preview', { rule })
  },
  
  // 打包结构
  getStructures() {
    return api.get<PackageStructure[]>('/naming-templates/structures')
  },
  
  createStructure(data: Partial<PackageStructure>) {
    return api.post<PackageStructure>('/naming-templates/structures', data)
  },
  
  updateStructure(id: number, data: Partial<PackageStructure>) {
    return api.put<PackageStructure>(`/naming-templates/structures/${id}`, data)
  },
  
  deleteStructure(id: number) {
    return api.delete(`/naming-templates/structures/${id}`)
  }
}
