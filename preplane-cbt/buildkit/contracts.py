"""Fixed integration contracts. The model never supplies file paths or shell commands."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = (
    'weak_topics', 'events_from_history', 'choose_plan', 'schedule', 'select_groups',
    'quotas', 'grade_multi', 'freeze', 'merge', 'decide', 'get_or_create', 'finish_once',
    'parse_questions', 'changes', 'transition', 'analyse', 'roster_report', 'class_report',
    'nextIndex', 'createSaver', 'installPack', 'reduce_events', 'paired_change', 'step'
)
JS = (19, 20, 21)
HINTS = {
    1: 'First deduplicate by id. Use the original case. Sort by (Fraction(right,seen), -seen, subject, topic).',
    2: 'Return a list. Use type(x) is int for indexes and preserve blanks as None.',
    3: 'Return a list. Use reverse capacity iteration. An ID can appear at most once.',
    4: 'Use ISO strings for due and day. processed is a new list of event IDs.',
    5: 'Return a list of question IDs or None. A group may be used only once.',
    6: 'Return a dict with keys easy, medium, hard. Only consider categories with available seats left.',
    7: 'key is a set. Raise ValueError for invalid input. Never use floats for partial marks.',
    8: 'On invalid input raise ValueError. Exclude the key and explanation from the public result.',
    9: 'Use ValueError for illegal inputs. Return conflict indexes in ascending order.',
    10: 'Use ValueError on invalid clocks. now is always a supplied integer.',
    11: 'Include the migration as CREATE TABLE IF NOT EXISTS request_keys(uid INTEGER,client_key TEXT,fingerprint TEXT,aid INTEGER,PRIMARY KEY(uid,client_key)) inside the function using db.execute. No import or commit needed.',
    12: 'Use db.execute with parameters. db returns tuples. Reject bad scores with ValueError. Never commit.',
    13: 'Use csv.DictReader and io.StringIO. The correct key in the output must be an integer.',
    14: 'Use ValueError for invalid inputs. A reorder alone yields only ["reorder_only"].',
    15: 'Use roles author/reviewer/operator. Actions submit/approve/return/publish/retire lead to submitted/approved/returned/published/retired. Use ValueError for denials. Audit keys actor_id,version,before,after,action,reason.',
    16: 'Use ValueError for invalid rows. An unselected option has count zero.',
    17: 'Use status strings submitted, in_progress, absent. Return a list of tuples.',
    18: 'Return ONLY one SELECT or WITH statement. Role is teacher. Return exactly two columns student_id and numeric ratio or NULL, ordered by student_id. Use :teacher, :school, :class. No DDL.',
    19: 'Use function nextIndex(index,key,count,columns). Keys are ArrowLeft, ArrowRight, ArrowUp, ArrowDown, Home, End. Use throw new RangeError for invalid inputs.',
    20: 'Use function createSaver(send,initialRevision). JSON.parse(JSON.stringify(x)) is available. No setTimeout or structuredClone. Return {edit,flush}.',
    21: 'Use async function installPack(manifest,store,fetchItem,verify). Manifest has version and ids. All store methods may return promises. verify(id,item) may return a promise.',
    22: 'This is a pure simulation. Do not authorize any purchase. Return a sorted list of order identifiers.',
    23: 'Return (eligible_count, median_percentage_point_change) or None. The minimum counts learners.',
    24: 'Return step(state,event) plus a unittest.TestCase class running itertools.permutations. Use state keys owner,revision,answers,deadline,ended,score,key. Event keys type,actor,now and for writes revision,answers. Raise PermissionError for foreign actors, ValueError for stale writes. Return a new state dict. No unittest.main().'
}


def filename(n):
    if type(n) is not int or not 1 <= n <= len(MODULES):
        raise ValueError('Unknown assignment')
    return MODULES[n-1] + ('.js' if n in JS else '.sql' if n == 18 else '.py')


def instruction(n, task, error='', prior=''):
    language = 'JavaScript' if n in JS else 'SQLite' if n == 18 else 'Python 3.10'
    example = ''
    if error:
        example = '\nPrevious failure: '+error[:250]
        if prior and len(prior) <= 1400:
            example += '\nPrevious implementation to correct:\n'+prior
        example += '\nCorrect this issue and return a complete replacement.'
    scope = 'Include the requested unittest class.' if n == 24 else 'Tests and demonstrations are handled by the application. Omit them.'
    return (task.strip()+example+'\n\nIntegration contract for '+filename(n)+':\n'+HINTS[n]+
            '\nOutput ONLY the '+language+' source. '+scope+
            ' No Markdown, examples, comments outside the code, print statements or explanations. '
            'Keep the specified entry point. No placeholders, external packages, file or network access.'
            ' Use only standard data structures. No module.exports or export keyword.')


SYSTEM = ('Implement a single PrepLane CBT feature. Follow the final integration contract for '
          'the exact output format. Use real executable source. The host supplies tests, '
          'the database handle and any callbacks. Never supply a file path or a shell command.')
