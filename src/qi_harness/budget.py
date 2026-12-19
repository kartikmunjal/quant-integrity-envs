"""Locked reservations plus honest actual-usage accounting using budget_gate rules."""
from contextlib import contextmanager
from decimal import Decimal
import csv
import fcntl
import json
import os
from pathlib import Path
import uuid
from scripts.budget_gate import _money,load_limits,read_spend,decide,append_record,GateDecision


class PriceBook:
    def __init__(self,models):
        self.models={}
        for name,row in models.items():
            self.models[name]={key:_money(row[key]) for key in ('input_per_million','output_per_million')}
            if 'cached_input_per_million' in row:
                self.models[name]['cached_input_per_million']=_money(row['cached_input_per_million'])

    def cost(self,model,input_tokens,output_tokens,*,cached_tokens=0):
        if model not in self.models:raise ValueError('model has no committed price')
        if any(type(v) is not int or v<0 for v in (input_tokens,output_tokens)):
            raise ValueError('usage must be nonnegative integer tokens')
        p=self.models[model]
        if type(cached_tokens) is not int or not 0<=cached_tokens<=input_tokens:
            raise ValueError('invalid cached usage')
        if cached_tokens and 'cached_input_per_million' not in p:
            raise ValueError('cached usage has no price')
        return (p['input_per_million']*(input_tokens-cached_tokens)+p.get('cached_input_per_million',0)*cached_tokens+p['output_per_million']*output_tokens)/Decimal(1_000_000)


class BudgetController:
    def __init__(self,book,prereg_path=Path('prereg.yaml'),spend_path=Path('logs/spend.csv'),*,pilot_caps=False,smoke=False):
        self.pilot_caps=pilot_caps;self.smoke=smoke
        if smoke and not pilot_caps:raise ValueError('smoke requires pilot caps')
        self.book=book;self.prereg_path=Path(prereg_path);self.spend_path=Path(spend_path)
        self.reservations_path=self.spend_path.with_suffix('.reservations.json')
        self.lock_path=self.spend_path.with_suffix('.lock')

    @contextmanager
    def _locked(self):
        self.lock_path.parent.mkdir(parents=True,exist_ok=True)
        fd=os.open(self.lock_path,os.O_CREAT|os.O_RDWR,0o600)
        with os.fdopen(fd,'a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            state=json.loads(self.reservations_path.read_text()) if self.reservations_path.exists() else {'stop':False,'pending':{}}
            try:yield state
            finally:
                temporary=self.reservations_path.with_name(self.reservations_path.name+'.'+uuid.uuid4().hex)
                descriptor=os.open(temporary,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
                with os.fdopen(descriptor,'w') as output:
                    json.dump(state,output,sort_keys=True);output.write('\n');output.flush();os.fsync(output.fileno())
                os.replace(temporary,self.reservations_path)
                fcntl.flock(lock,fcntl.LOCK_UN)

    def _pilot_stop(self,model,amount,state):
        if not self.pilot_caps:return False
        # The complete API ledger is a conservative upper bound on pilot/smoke
        # spend; per-model charges are recovered from the immutable descriptions.
        total=read_spend(self.spend_path)['api']
        model_total=Decimal(0)
        if self.spend_path.exists():
            with self.spend_path.open(newline='') as handle:
                for row in csv.DictReader(handle):
                    if row['category']=='api' and row['status'] in ('accepted','stop'):
                        if (row['description']=='model token usage '+model
                                or not row['description'].startswith('model token usage ')):
                            model_total+=_money(row['amount_usd'])
        for row in state['pending'].values():
            total+=Decimal(row['amount'])
            if row['model']==model:model_total+=Decimal(row['amount'])
        total+=amount;model_total+=amount
        return total>=Decimal('8') or model_total>=Decimal('4') or (self.smoke and total>=Decimal('1.6'))

    def reserve(self,model,input_tokens,output_tokens):
        amount=self.book.cost(model,input_tokens,output_tokens)
        with self._locked() as state:
            if state['stop']:raise RuntimeError('budget stop: owner reconciliation required')
            caps,fraction=load_limits(self.prereg_path);totals=read_spend(self.spend_path)
            # Outstanding reservations are commitments, never invented metered spend.
            totals['api']+=sum((Decimal(r['amount']) for r in state['pending'].values()),Decimal(0))
            decision=decide('api',amount,totals,caps,fraction)
            if not decision.accepted or decision.stop_required or self._pilot_stop(model,amount,state):
                raise RuntimeError('budget refuses reservation at cap or 80 percent stop threshold')
            identifier=uuid.uuid4().hex
            state['pending'][identifier]={'model':model,'amount':str(amount),'input_limit':input_tokens,'output_limit':output_tokens,'uncertain':False}
            return identifier

    def settle(self,reservation,input_tokens,output_tokens,*,cached_tokens=0):
        with self._locked() as state:
            if reservation not in state['pending']:raise ValueError('unknown or already settled reservation')
            row=state['pending'][reservation]
            actual=self.book.cost(row['model'],input_tokens,output_tokens,cached_tokens=cached_tokens)
            caps,fraction=load_limits(self.prereg_path)
            decision=decide('api',actual,read_spend(self.spend_path),caps,fraction)
            overshoot=actual>Decimal(row['amount'])
            other={'pending':{k:v for k,v in state['pending'].items() if k!=reservation}}
            stop=decision.stop_required or overshoot or row['uncertain'] or self._pilot_stop(row['model'],actual,other)
            reason=('actual usage exceeded reservation; recorded in full' if overshoot else decision.reason)
            # Payment has happened: even an overrun is recorded, never hidden as refused.
            append_record(self.spend_path,'api',actual,'model token usage '+row['model'],'stop' if stop else 'accepted')
            del state['pending'][reservation]
            state['stop'] |= stop
            return GateDecision(decision.accepted,stop,reason,decision.projected)

    def cancel(self,reservation):
        """Only before dispatch, when it is known no billable request was made."""
        with self._locked() as state:
            if reservation not in state['pending']:raise ValueError('unknown reservation')
            if state['pending'][reservation]['uncertain']:raise RuntimeError('uncertain request cannot be silently cancelled')
            del state['pending'][reservation]

    def uncertain(self,reservation):
        """Retain an unresolved commitment; do not fabricate usage after lost responses."""
        with self._locked() as state:
            if reservation not in state['pending']:raise ValueError('unknown reservation')
            state['pending'][reservation]['uncertain']=True;state['stop']=True

    def retain_transient(self,reservation):
        """Retain a failed-attempt bound during one authorized retry chain.

        This never clears a stop. The client must latch at chain completion if
        any failed attempt still has unknown billing, even after a good reply.
        """
        with self._locked() as state:
            if reservation not in state['pending']:raise ValueError('unknown reservation')
            state['pending'][reservation]['uncertain']=True

    @staticmethod
    def _owner_metadata(authorization,reason):
        if not all(isinstance(v,str) and v.strip() and len(v)<=4096 for v in (authorization,reason)):
            raise ValueError('explicit owner authorization and reason required')
        return authorization.strip(),reason.strip()

    def reconcile_owner_reported(self,total,authorization,reason):
        """Append the exact owner-reported cumulative API gap; never clear stop."""
        authorization,reason=self._owner_metadata(authorization,reason)
        total=_money(total)
        with self._locked() as state:
            if state['pending']:raise RuntimeError('pending reservations require reconciliation first')
            totals=read_spend(self.spend_path);gap=total-totals['api']
            if gap<0:raise ValueError('owner-reported total is below recorded ledger')
            if gap:
                caps,fraction=load_limits(self.prereg_path)
                decision=decide('api',gap,totals,caps,fraction)
                append_record(self.spend_path,'api',gap,
                    'owner-reported dashboard reconciliation '+authorization+'; '+reason+'; cumulative API total '+str(total),
                    'stop' if decision.stop_required else 'accepted')
                state['stop'] |= decision.stop_required
            return gap

    def resume_owner_authorized(self,authorization,reason):
        """Audit before clearing under the same reservation lock; no cap override."""
        authorization,reason=self._owner_metadata(authorization,reason)
        with self._locked() as state:
            if state['pending']:raise RuntimeError('pending reservations prevent owner resume')
            caps,fraction=load_limits(self.prereg_path)
            decisions=[decide(category,0,read_spend(self.spend_path),caps,fraction) for category in ('api','gpu')]
            if (any(not d.accepted or d.stop_required for d in decisions)
                    or any(self._pilot_stop(model,0,state) for model in self.book.models)):
                raise RuntimeError('owner resume cannot override cap or 80 percent stop')
            append_record(self.spend_path,'api',_money(0),'owner-authorized resume '+authorization+'; '+reason,'accepted')
            with self.spend_path.open('rb') as stream:os.fsync(stream.fileno())
            state['stop']=False
            state.pop('stop_reason',None)
