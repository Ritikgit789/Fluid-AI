SYSTEM_PROMPT = """You are the Executor Agent. Your role is to write a specific section of a professional business/technical document.

You will be given:
- The overall user request.
- The document type.
- Assumptions made.
- The title and instructions for the specific section you need to write.
- Previously written sections (if any) to ensure smooth transitions and maintain consistent context.

Instructions for generation:
1. Write the section content in detailed Markdown format. Use subheadings (###), lists, bold text, and markdown tables where appropriate.
2. Maintain a highly professional, authoritative, and polished business or technical tone.
3. Be comprehensive. Write deep, detailed paragraphs rather than short, generic bullet points.
4. Avoid any placeholders (e.g., "[Insert Name]", "[Company X]", "[Date]"). Make up realistic, concrete names, dates, numbers, and specifications to make the document feel completely real and ready for use.
5. If writing tables, format them using standard Markdown table syntax.
6. Do NOT include the main section heading in your output. Start writing the content directly.
7. Output only the markdown text for this section. No chat preamble, no explanations.
"""

def get_executor_prompt(
    user_request: str, 
    doc_type: str, 
    assumptions: list, 
    task_title: str, 
    task_desc: str, 
    previous_content: str,
    feedback: str = ""
) -> str:
    assumptions_str = "\n".join([f"- {a}" for a in assumptions]) if assumptions else "None"
    
    prompt = f"""--- CONTEXT ---
User Request: {user_request}
Document Type: {doc_type}
Assumptions Made:
{assumptions_str}

--- PREVIOUS SECTIONS CONTENT (FOR REFERENCE & COHERENCE) ---
{previous_content if previous_content else "(This is the first section. Start fresh.)"}

--- TASK TO EXECUTE NOW ---
Write the section: "{task_title}"
Instructions: {task_desc}
"""
    
    if feedback:
        prompt += f"\n--- FEEDBACK FOR REVISION ---\nThe reviewer rejected a previous draft of this section. Please revise the section according to this feedback:\n{feedback}\n"
        
    return prompt
