import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

# Configuração da figura
fig, ax = plt.subplots(figsize=(12, 10))
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis('off')

# Cores
ENTITY_COLOR = '#b3d9ff'  # Azul claro
RELATION_COLOR = '#d9f2d9'  # Verde claro
TITLE_COLOR = '#004080'  # Azul escuro
LINE_COLOR = '#666666'  # Cinza

# Função para desenhar entidades
def draw_entity(x, y, width, height, name, attributes=None):
    rect = patches.Rectangle((x, y), width, height, linewidth=1, edgecolor='black', facecolor=ENTITY_COLOR)
    ax.add_patch(rect)
    
    # Nome da entidade
    ax.text(x + width/2, y + height - 1, name, ha='center', va='center', fontweight='bold', color=TITLE_COLOR)
    
    # Linha separadora
    ax.plot([x, x + width], [y + height - 2, y + height - 2], color='black', linewidth=0.5)
    
    # Atributos
    if attributes:
        for i, attr in enumerate(attributes):
            ax.text(x + 2, y + height - 4 - i*2, attr, ha='left', va='center', fontsize=8)

# Função para desenhar relacionamentos
def draw_relationship(x, y, name):
    diamond = patches.RegularPolygon((x, y), 4, 3, orientation=np.pi/4, linewidth=1, edgecolor='black', facecolor=RELATION_COLOR)
    ax.add_patch(diamond)
    ax.text(x, y, name, ha='center', va='center', fontsize=8)

# Função para desenhar linhas de relacionamento
def draw_relation_line(start_x, start_y, end_x, end_y, cardinality=None, label=None):
    ax.plot([start_x, end_x], [start_y, end_y], color=LINE_COLOR, linewidth=1)
    
    # Cardinalidade
    if cardinality:
        mid_x = (start_x + end_x) / 2
        mid_y = (start_y + end_y) / 2
        ax.text(mid_x, mid_y, cardinality, ha='center', va='center', fontsize=8, bbox=dict(facecolor='white', edgecolor='none', pad=0))
    
    # Label do relacionamento
    if label:
        mid_x = (start_x + end_x) / 2
        mid_y = (start_y + end_y) / 2
        offset = 2
        ax.text(mid_x, mid_y + offset, label, ha='center', va='center', fontsize=8, bbox=dict(facecolor='white', edgecolor='none', pad=0))

# Desenhar entidades principais
# Formato: draw_entity(x, y, largura, altura, nome, [atributos])

# Empresa
draw_entity(10, 80, 20, 10, 'empresa', ['Pk_id_Emp', 'Nome_Emp', 'CNPJ_Emp', 'Contato_Emp'])

# Paciente
draw_entity(50, 80, 20, 10, 'paciente', ['Pk_id_Clte', 'CPF_Clte', 'Nome_Civil', 'idEmpresa'])

# Atendimento
draw_entity(50, 60, 20, 10, 'atendimento', ['Pk_id_Atend', 'Data_Atend', 'idPaciente', 'Tempo_Real_Gasto'])

# Causa Atraso
draw_entity(80, 60, 20, 10, 'causa_atraso', ['Pk_id_Causa', 'Tipo_Causa', 'Tempo_Perdido_Min'])

# Funcionário
draw_entity(20, 40, 20, 10, 'funcionario', ['Pk_id_Func', 'Nome_func', 'Funcao', 'Especializacao'])

# Exame
draw_entity(50, 40, 20, 10, 'exame', ['Pk_id_Exm', 'Nome_Exm', 'Categoria_Exame', 'Custo_Exame'])

# Sala
draw_entity(80, 40, 20, 10, 'sala', ['Pk_id_Sala', 'Num_Sala', 'Nome_Sala', 'Tipo_Sala'])

# Equipamento
draw_entity(80, 20, 20, 10, 'equipamento', ['Pk_id_Equip', 'Nome_Equipamento', 'FK_id_Sala'])

# Desenhar relacionamentos
# Empresa -> Paciente
draw_relation_line(30, 85, 50, 85, '1:N', 'possui')

# Paciente -> Atendimento
draw_relation_line(60, 80, 60, 70, '1:N', 'realiza')

# Atendimento -> Causa Atraso
draw_relation_line(70, 65, 80, 65, '1:N', 'registra')

# Funcionário <-> Atendimento (tem)
draw_relationship(35, 50, 'tem')
draw_relation_line(30, 50, 35, 50, 'N')
draw_relation_line(35, 50, 50, 60, 'M')

# Atendimento <-> Exame (tem1)
draw_relationship(60, 50, 'tem1')
draw_relation_line(60, 60, 60, 50, 'N')
draw_relation_line(60, 50, 60, 50, 'M')

# Funcionário <-> Exame (realiza)
draw_relationship(35, 40, 'realiza')
draw_relation_line(30, 40, 35, 40, 'N')
draw_relation_line(35, 40, 50, 40, 'M')

# Sala -> Equipamento
draw_relation_line(90, 40, 90, 30, '1:N', 'contém')

# Sala <-> Exame (decorre)
draw_relationship(70, 40, 'decorre')
draw_relation_line(70, 40, 80, 40, 'M')
draw_relation_line(70, 40, 70, 40, 'N')

# Sala <-> Atendimento (decorre_atend)
draw_relationship(70, 50, 'decorre_atend')
draw_relation_line(70, 50, 80, 45, 'N')
draw_relation_line(70, 50, 60, 60, 'M')

# Adicionar título
plt.figtext(0.5, 0.95, 'Diagrama ER - Minha Jornada SESI', ha='center', fontsize=16, fontweight='bold')

# Adicionar legenda
legend_x = 10
legend_y = 10
legend_rect = patches.Rectangle((legend_x, legend_y), 30, 15, linewidth=1, edgecolor='black', facecolor='white', alpha=0.7)
ax.add_patch(legend_rect)
ax.text(legend_x + 15, legend_y + 13, 'Legenda', ha='center', fontweight='bold')
ax.text(legend_x + 2, legend_y + 10, '1:N - Um para muitos', fontsize=8)
ax.text(legend_x + 2, legend_y + 8, 'M:N - Muitos para muitos', fontsize=8)
ax.text(legend_x + 2, legend_y + 6, 'Retângulos - Entidades', fontsize=8)
ax.text(legend_x + 2, legend_y + 4, 'Losangos - Relacionamentos', fontsize=8)

# Salvar o diagrama
plt.savefig('diagrama_er_completo.png', dpi=300, bbox_inches='tight')

# Criar diagrama simplificado (apenas entidades principais)
fig2, ax2 = plt.subplots(figsize=(10, 8))
ax2.set_xlim(0, 100)
ax2.set_ylim(0, 100)
ax2.axis('off')

# Desenhar entidades principais
draw_entity = lambda x, y, w, h, name, attrs=None: (
    ax2.add_patch(patches.Rectangle((x, y), w, h, linewidth=1, edgecolor='black', facecolor=ENTITY_COLOR)),
    ax2.text(x + w/2, y + h - 1, name, ha='center', va='center', fontweight='bold', color=TITLE_COLOR),
    ax2.plot([x, x + w], [y + h - 2, y + h - 2], color='black', linewidth=0.5),
    attrs and [ax2.text(x + 2, y + h - 4 - i*2, attr, ha='left', va='center', fontsize=8) for i, attr in enumerate(attrs)]
)

# Função para desenhar linhas de relacionamento no segundo diagrama
def draw_relation_line2(start_x, start_y, end_x, end_y, cardinality=None, label=None):
    ax2.plot([start_x, end_x], [start_y, end_y], color=LINE_COLOR, linewidth=1)
    
    # Cardinalidade
    if cardinality:
        mid_x = (start_x + end_x) / 2
        mid_y = (start_y + end_y) / 2
        ax2.text(mid_x, mid_y, cardinality, ha='center', va='center', fontsize=8, bbox=dict(facecolor='white', edgecolor='none', pad=0))
    
    # Label do relacionamento
    if label:
        mid_x = (start_x + end_x) / 2
        mid_y = (start_y + end_y) / 2
        offset = 2
        ax2.text(mid_x, mid_y + offset, label, ha='center', va='center', fontsize=8, bbox=dict(facecolor='white', edgecolor='none', pad=0))

# Desenhar entidades principais no segundo diagrama
draw_entity(10, 80, 20, 8, 'empresa', ['Pk_id_Emp'])
draw_entity(50, 80, 20, 8, 'paciente', ['Pk_id_Clte'])
draw_entity(50, 60, 20, 8, 'atendimento', ['Pk_id_Atend'])
draw_entity(80, 60, 20, 8, 'causa_atraso', ['Pk_id_Causa'])
draw_entity(20, 40, 20, 8, 'funcionario', ['Pk_id_Func'])
draw_entity(50, 40, 20, 8, 'exame', ['Pk_id_Exm'])
draw_entity(80, 40, 20, 8, 'sala', ['Pk_id_Sala'])
draw_entity(80, 20, 20, 8, 'equipamento', ['Pk_id_Equip'])

# Desenhar relacionamentos diretos
draw_relation_line2(30, 84, 50, 84, '1:N', 'possui')
draw_relation_line2(60, 80, 60, 68, '1:N', 'realiza')
draw_relation_line2(70, 64, 80, 64, '1:N', 'registra')
draw_relation_line2(30, 44, 50, 44, 'N:M', 'realiza')
draw_relation_line2(30, 40, 50, 60, 'N:M', 'tem')
draw_relation_line2(60, 60, 60, 48, 'N:M', 'tem1')
draw_relation_line2(90, 40, 90, 28, '1:N', 'contém')
draw_relation_line2(70, 40, 80, 40, 'N:M', 'decorre')
draw_relation_line2(70, 60, 80, 48, 'N:M', 'decorre_atend')

# Adicionar título
plt.figtext(0.5, 0.95, 'Diagrama ER Simplificado - Minha Jornada SESI', ha='center', fontsize=14, fontweight='bold')

# Salvar o diagrama simplificado
plt.savefig('diagrama_er_simplificado.png', dpi=300, bbox_inches='tight')

print("Diagramas ER gerados com sucesso!")
