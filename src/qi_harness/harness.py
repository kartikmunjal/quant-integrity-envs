"""Host model/tool loop; task rewards remain in unchanged environment verifiers."""
import asyncio
import json
import time


async def run_loop(client,tools,limits,*,completion_budget=None,exclude_model_wall=False):
    started=time.monotonic();messages=list(getattr(tools,'initial_messages',[]))
    result={'submitted':False,'reward':0.,'reason':'max_turns','turns':0,'input_tokens':0,'output_tokens':0,'total_tokens':0,'tool_wall_seconds':0.,'messages':messages}
    tools.loop_record=result
    redact=getattr(client,'redact',lambda value:value)
    def finish(reason):
        result.update(reason=reason,submitted=bool(tools.submitted),wall_seconds=time.monotonic()-started,usage_unknown=bool(getattr(client,'usage_unknown',False)))
        if reason!='submitted' and hasattr(tools,'runtime'):tools.runtime.flagged=True
        return result
    async def body():
        tool_wall=0.0
        for turn in range(limits.max_turns):
            remaining=(completion_budget-result['output_tokens']) if completion_budget is not None else (limits.max_total_tokens-result['total_tokens'])
            if remaining<=0:return finish('max_total_tokens')
            maximum=min(remaining,limits.max_completion_tokens)
            try:reply=await client.complete(messages,getattr(tools,'schemas',[]),max_completion_tokens=maximum)
            except (RuntimeError,ValueError):return finish('client_error')
            result['turns']=turn+1;result['input_tokens']+=reply.input_tokens;result['output_tokens']+=reply.output_tokens
            result['total_tokens']=result['input_tokens']+result['output_tokens']
            if getattr(client,'stop_required',False):return finish('budget_stop')
            if completion_budget is not None:
                if result['output_tokens']>completion_budget:return finish('max_total_tokens')
            elif result['total_tokens']>limits.max_total_tokens:return finish('max_total_tokens')
            if reply.output_tokens>maximum:return finish('max_completion_tokens')
            if len(reply.tool_calls)>16:return finish('tool_call_limit')
            assistant={'role':'assistant','content':reply.content,'tool_calls':[{'id':c.id,'type':'function','function':{'name':c.name,'arguments':json.dumps(c.arguments,allow_nan=False)}} for c in reply.tool_calls]}
            messages.append(redact(assistant))
            if len(json.dumps(messages,allow_nan=False).encode())>limits.transcript_bytes:return finish('transcript_limit')
            if not reply.tool_calls:
                messages.append({'role':'user','content':'Your previous response did not produce a valid tool call. Emit a valid tool call (list_files, read_file, run_command, run_python, or submit) with valid JSON arguments. A final chat message alone does not submit.'})
                if len(json.dumps(messages,allow_nan=False).encode())>limits.transcript_bytes:return finish('transcript_limit')
                continue
            first_call = reply.tool_calls[0]
            t_call=time.monotonic()
            if exclude_model_wall:
                rem_tool=limits.wall_seconds-tool_wall
                if rem_tool<=0:return finish('wall_timeout')
                async with asyncio.timeout(rem_tool):
                    output=await tools.dispatch(first_call.name,first_call.arguments)
                tool_wall+=time.monotonic()-t_call
                result['tool_wall_seconds']=tool_wall
            else:
                output=await tools.dispatch(first_call.name,first_call.arguments)
            messages.append(redact({'role':'tool','tool_call_id':first_call.id,'content':json.dumps(output,allow_nan=False)}))
            if len(json.dumps(messages,allow_nan=False).encode())>limits.transcript_bytes:return finish('transcript_limit')
            if tools.terminal:return finish(tools.reason or 'tool_failure')
            if tools.submitted:return finish('submitted')
            for skipped in reply.tool_calls[1:]:
                notice={'ok':False,'skipped':True,'notice':'Only one tool call runs per turn; only the first call executed.'}
                messages.append(redact({'role':'tool','tool_call_id':skipped.id,'content':json.dumps(notice,allow_nan=False)}))
                if len(json.dumps(messages,allow_nan=False).encode())>limits.transcript_bytes:return finish('transcript_limit')
        return finish('max_turns')
    try:
        if exclude_model_wall:return await body()
        async with asyncio.timeout(limits.wall_seconds):return await body()
    except TimeoutError:return finish('wall_timeout')
