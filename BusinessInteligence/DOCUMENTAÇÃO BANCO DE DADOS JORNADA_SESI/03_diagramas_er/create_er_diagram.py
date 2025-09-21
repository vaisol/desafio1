import graphviz

# Criar um novo grafo direcionado
er = graphviz.Digraph("ER_Diagram", format="png")
er.attr(rankdir="LR", size="8,5")

# Definir estilo dos nós
er.attr("node", shape="box", style="filled", fillcolor="lightblue", fontname="Arial")
er.attr("edge", fontname="Arial")

# Adicionar nós para as tabelas principais
er.node("empresa", "empresa\\n(Empresas Clientes)")
er.node("paciente", "paciente\\n(Trabalhadores)")
er.node("atendimento", "atendimento\\n(Atendimentos)")
er.node("exame", "exame\\n(Catálogo de Exames)")
er.node("funcionario", "funcionario\\n(Profissionais)")
er.node("sala", "sala\\n(Salas de Atendimento)")
er.node("equipamento", "equipamento\\n(Equipamentos)")
er.node("causa_atraso", "causa_atraso\\n(Causas de Atraso)")

# Adicionar nós para as tabelas de relacionamento
er.node("tem", "tem", shape="diamond", fillcolor="lightgreen")
er.node("tem1", "tem1", shape="diamond", fillcolor="lightgreen")
er.node("realiza", "realiza", shape="diamond", fillcolor="lightgreen")
er.node("relaliza", "relaliza", shape="diamond", fillcolor="lightgreen")
er.node("decorre", "decorre", shape="diamond", fillcolor="lightgreen")
er.node("decorre_atend", "decorre_atend", shape="diamond", fillcolor="lightgreen")
er.node("temp_med_exame_func", "temp_med_exame_func\\n(Tempos Médios)", fillcolor="lightyellow")

# Adicionar relacionamentos
er.edge("empresa", "paciente", label="1:N")
er.edge("paciente", "atendimento", label="1:N")
er.edge("atendimento", "causa_atraso", label="1:N")
er.edge("atendimento", "tem", label="1:N")
er.edge("tem", "funcionario", label="N:1")
er.edge("atendimento", "tem1", label="1:N")
er.edge("tem1", "exame", label="N:1")
er.edge("funcionario", "realiza", label="1:N")
er.edge("realiza", "exame", label="N:1")
er.edge("paciente", "relaliza", label="1:N")
er.edge("relaliza", "exame", label="N:1")
er.edge("sala", "equipamento", label="1:N")
er.edge("sala", "decorre", label="1:N")
er.edge("decorre", "exame", label="N:1")
er.edge("sala", "decorre_atend", label="1:N")
er.edge("decorre_atend", "atendimento", label="N:1")
er.edge("funcionario", "temp_med_exame_func", label="1:N")

# Renderizar o diagrama
er.render("diagrama_er_completo", cleanup=True)

# Criar diagrama simplificado
er_simple = graphviz.Digraph("ER_Diagram_Simple", format="png")
er_simple.attr(rankdir="TB", size="8,5")
er_simple.attr("node", shape="box", style="filled", fillcolor="lightblue", fontname="Arial")
er_simple.attr("edge", fontname="Arial")

# Adicionar nós para as tabelas principais
er_simple.node("empresa", "empresa")
er_simple.node("paciente", "paciente")
er_simple.node("atendimento", "atendimento")
er_simple.node("exame", "exame")
er_simple.node("funcionario", "funcionario")
er_simple.node("sala", "sala")
er_simple.node("equipamento", "equipamento")
er_simple.node("causa_atraso", "causa_atraso")

# Adicionar relacionamentos diretos
er_simple.edge("empresa", "paciente", label="possui")
er_simple.edge("paciente", "atendimento", label="realiza")
er_simple.edge("atendimento", "causa_atraso", label="registra")
er_simple.edge("atendimento", "funcionario", label="tem")
er_simple.edge("atendimento", "exame", label="tem1")
er_simple.edge("funcionario", "exame", label="realiza")
er_simple.edge("paciente", "exame", label="relaliza")
er_simple.edge("sala", "equipamento", label="contém")
er_simple.edge("sala", "exame", label="decorre")
er_simple.edge("sala", "atendimento", label="decorre_atend")
er_simple.edge("funcionario", "temp_med_exame_func", label="possui")

# Renderizar o diagrama simplificado
er_simple.render("diagrama_er_simplificado", cleanup=True)

