import json
import logging
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

logger = logging.getLogger(__name__)

from src.strategy_bank import (
    CENTRAL_IDEA_STRATEGIES,
    PRINTED_MAIN_IDEA_MODES,
    READING_ORGANIZERS,
    CRITICAL_THINKING_STRATEGIES,
    VOCAB_MODES,
    READING_MODES,
    OPTIONAL_TWR_STRATEGIES,
    CHAPTER_STANDARDS_MAP,
    get_strategy_by_code,
)
from src.blueprint_designer import recommend_section_strategies
from src.agent_team import (
    SOLID_LINE,
    DOTTED_LINE,
    sanitize_aesthetics,
    enforce_page_budget_guardrail,
)
from src.i18n import (
    t,
    get_localized_strategy_name,
    get_localized_section_meta,
)


# ─────────────────────────────────────────────────────────────────────────────
# CURATED 100% PASSAGE-GROUNDED KNOWLEDGE BASE FOR CHAPTER 5 (ALL 17 SPREADS)
# ─────────────────────────────────────────────────────────────────────────────

CHAPTER_5_KNOWLEDGE_BASE: Dict[str, Dict[str, Any]] = {
    "1.1": {
        "printed_main_idea": "After the French and Indian War, the British government enacted laws that restricted some of the colonies' freedoms.",
        "exemplar_central_idea": "Although colonists felt optimistic after helping Britain win the French and Indian War, King George III and Parliament angered both western settlers and eastern city residents by passing the Proclamation of 1763 and the Quartering Act of 1765 to control the colonies.",
        "scaffolded_central_idea_stem": "Although colonists were optimistic after the French and Indian War, tensions grew because King George III passed the _________________________ (which banned settling west of the Appalachians) and Parliament passed the _________________________ (which forced colonists to house British soldiers).",
        "word_bank": ["Proclamation of 1763", "Quartering Act", "Appalachian Mountains", "militias", "Covenant Chain", "freedoms"],
        "subheadings": [
            {
                "name": "PROBLEMS ARISE (p. 178)",
                "gist": "King George III issued the Proclamation of 1763 to ban colonial settlement west of the Appalachian Mountains and keep peace with Native Americans.",
                "cause": "After the costly French and Indian War, King George III wanted to maintain control of the colonies and limit conflict between colonists and Native Americans.",
                "effect": "The king issued the **Proclamation of 1763**, ordering colonists to stay east of the Appalachian Mountains, which angered western settlers.",
                "say_something_q": "Why did King George III issue the Proclamation of 1763, and how did western settlers react to it?",
                "cloze_stmt": "To prevent costly fighting with Native Americans after the war, King George III issued the _________________________, which banned colonists from settling west of the _________________________ Mountains.",
                "citation": '[p. 178, "PROBLEMS ARISE", ¶3–4]',
            },
            {
                "name": "SOLDIERS IN THE COLONIES (pp. 178–179)",
                "gist": "Parliament passed the Quartering Act in 1765 requiring colonists to house British troops in port cities, while western migration strained the Covenant Chain.",
                "cause": "Britain moved soldiers into port cities like New York and Boston to enforce laws and passed the **Quartering Act (1765)** requiring colonists to house them.",
                "effect": "The New York assembly refused to enforce the law, and the presence of troops provoked hostility among civilians who began identifying more as Americans.",
                "say_something_q": "What did the Quartering Act of 1765 require, and how did it affect relations between British soldiers and colonial civilians?",
                "cloze_stmt": "In 1765, Parliament passed the _________________________, forcing colonists in port cities like New York and Boston to provide housing for British soldiers in inns, stables, and barns.",
                "citation": '[pp. 178–179, "SOLDIERS IN THE COLONIES", ¶1–4]',
            },
        ],
        "perspectives": {
            "side_a_label": "British Government (King George III & Parliament)",
            "side_a_point": "Believed the colonies existed to support the mother country, needed to stay east of the Appalachians to keep peace, and should house British troops enforcing the law [p. 178, ¶3; p. 179, ¶1].",
            "side_b_label": "American Colonists (Western Settlers & Port Cities)",
            "side_b_point": "Felt the Proclamation of 1763 restricted their freedom to expand westward and resented being forced to house peacetime soldiers under the Quartering Act [p. 178, ¶4; p. 179, ¶3–4].",
        },
        "reading_check_a": "The Proclamation of 1763 aimed to limit contact and keep peace between colonists and Native Americans by banning settlement west of the Appalachians [p. 178, ¶3–4]; the Quartering Act required colonists to provide housing for British soldiers enforcing laws in port cities [pp. 178–179, ¶1–3].",
        "skill_q2_a": "Both eastern and western colonists felt British laws restricted their freedoms: western settlers objected to the Proclamation of 1763 blocking westward expansion [p. 178, ¶4], while eastern city residents resented being forced to house British troops under the Quartering Act [pp. 178–179, ¶1–4].",
        "word_meaning_q3_a": "'Prosperous' means economically successful and thriving after decades of economic growth [p. 178, \"PROBLEMS ARISE\", ¶2].",
        "critical_viewing_a": "The engraving of British troops in a colonial home shows the resentment and tension caused by forcing residents to quarter soldiers [p. 178]; the 1763 map shows that settlers pushing west of the Proclamation Line broke the peaceful promises of the Covenant Chain with the Iroquois League [p. 179, ¶5–6].",
        "inference": {
            "focus_question": "Was King George III's decision to ban settlement west of the Appalachians in the Proclamation of 1763 an understandable security policy or an unreasonable violation of colonial rights? Explain with evidence.",
            "menu_questions": [
                {
                    "lens": "Lens A (Compare & Contrast)",
                    "question": "How did colonial expectations after the French and Indian War clash with Parliament's priorities regarding western lands?",
                },
                {
                    "lens": "Lens B (Take a Stand / Significance)",
                    "question": "Which posed a more serious threat to British authority: Pontiac's frontier war or colonial defiance of the Proclamation Line? Defend your view.",
                },
                {
                    "lens": "Lens C (Equity & Perspectives)",
                    "question": "Did the Treaty of Paris and Proclamation of 1763 bring genuine peace and security to Native Americans, British soldiers, and colonial settlers? Explain.",
                },
            ],
            "clue1_source": "PROBLEMS ARISE (p. 178)",
            "clue2_source": "SOLDIERS IN THE COLONIES (pp. 178–179)",
            "exemplar_clue1": "Britain faced massive war debt after 1763 and Pontiac's War showed that settlers crossing the mountains provoked costly frontier wars with Native Americans [p. 178, ¶3–4].",
            "exemplar_clue2": "Parliament passed the Quartering Act of 1765 and stationed 10,000 soldiers in colonial port cities, which colonists resented as peacetime occupation [pp. 178–179, ¶1–4].",
            "exemplar_reasoning": "From the British crown's perspective, halting western settlement was a practical move to avoid expensive frontier wars, but colonists who fought for that land felt cheated out of their economic future.",
            "exemplar_conclusion": "While King George III viewed the Proclamation of 1763 as an understandable security measure to avoid costly frontier wars with Native Americans, colonists reasonably inferred that Parliament was restricting their hard-earned economic freedom and treating them as second-class subjects [pp. 178–179]. This created lasting resentment because settlers felt their wartime sacrifices were dismissed.",
            "scaffolded_clue1_hint": "Look back at PROBLEMS ARISE (p. 178) to find why the king issued the Proclamation of 1763.",
            "scaffolded_clue2_hint": "Look back at SOLDIERS IN THE COLONIES (pp. 178–179) to find why colonists resented the Quartering Act.",
            "scaffolded_reasoning_starter": "These details demonstrate that",
            "scaffolded_conclusion_starter": "Based on the text, I can infer that",
        },
    },
    "1.2": {
        "printed_main_idea": "British attempts to impose taxes and exert greater control over the colonies caused growing anger and resentment among colonists.",
        "exemplar_central_idea": "To pay off heavy debt from the French and Indian War and fund 10,000 soldiers, Prime Minister George Grenville and Parliament passed the Sugar Act and Currency Act of 1764, prompting colonists to protest 'no taxation without representation.'",
        "scaffolded_central_idea_stem": "To pay off its debt from the French and Indian War, Prime Minister _________________________ and Parliament passed the _________________________ and Currency Act of 1764, which colonists opposed because they had no _________________________ in Parliament.",
        "word_bank": ["revenue", "George Grenville", "Sugar Act", "Currency Act", "tyranny", "representation"],
        "subheadings": [
            {
                "name": "WAR DEBT (p. 180)",
                "gist": "Faced with huge war debt and the cost of keeping 10,000 troops in North America, Prime Minister George Grenville decided to tax the colonies directly for revenue.",
                "cause": "Britain had a hefty debt from the French and Indian War and was still paying to keep 10,000 soldiers in North America.",
                "effect": "Prime Minister **George Grenville** decided to seek **revenue** by taxing the colonies directly rather than letting colonial assemblies pass taxes.",
                "say_something_q": "Why did Britain need revenue after the French and Indian War, and what did Prime Minister George Grenville decide to do?",
                "cloze_stmt": "Because Britain needed _________________________ (income) to pay off its war debt and maintain 10,000 soldiers, Prime Minister _________________________ decided to tax the colonies directly.",
                "citation": '[p. 180, "WAR DEBT", ¶1–3]',
            },
            {
                "name": "ACTS OF PARLIAMENT (p. 181)",
                "gist": "Parliament passed the Sugar Act and Currency Act in 1764 and tightened the Navigation Acts, leading colonists to protest 'no taxation without representation.'",
                "cause": "In 1764, Parliament passed the **Sugar Act** (to stop molasses smuggling), the **Currency Act** (banning colonial paper money), and tightened the Navigation Acts.",
                "effect": "Colonists suffered money shortages, accused Britain of **tyranny**, and rallied behind the slogan **'no taxation without representation.'**",
                "say_something_q": "How did the Sugar Act and Currency Act of 1764 affect the colonies, and why did colonists call direct British taxes 'tyranny'?",
                "cloze_stmt": "In 1764, the _________________________ taxed molasses to stop smuggling and the _________________________ banned colonial paper money, leading colonists to protest 'no taxation without _________________________.'",
                "citation": '[p. 181, "ACTS OF PARLIAMENT", ¶1–5]',
            },
        ],
        "perspectives": {
            "side_a_label": "Prime Minister George Grenville & Parliament",
            "side_a_point": "Reasoned that because the colonies benefited most from the French and Indian War and were protected by 10,000 troops, Parliament had the right to tax them directly [p. 180, ¶1–3].",
            "side_b_label": "Colonial Merchants & Assemblies",
            "side_b_point": "Voiced grievances against mercantilist restrictions and argued Parliament could not impose direct taxes because colonists had no elected representatives in Parliament [p. 181, ¶3–5].",
        },
        "reading_check_a": "Britain tried to raise revenue and control the colonies by passing the Sugar Act (lowering the molasses duty to stop smuggling and collect revenue), passing the Currency Act (requiring British currency only), and tightening the Navigation Acts [p. 181, \"ACTS OF PARLIAMENT\", ¶1–4].",
        "skill_q2_a": "Both acts reinforced mercantilism—trade designed to bring wealth primarily to the mother country—by stopping colonial smuggling, banning colonial paper money, and forcing trade to benefit Britain [p. 181, ¶1–4].",
        "word_meaning_q3_a": "The Sugar and Currency Acts created a shortage of British currency, made business harder for colonial merchants, and provoked widespread grievances [p. 181, ¶1–3].",
        "critical_viewing_a": "The 1756 and 1759 colonial currency notes show how colonies relied on their own detailed paper money before the Currency Act of 1764 made colonial paper money useless [p. 181, ¶2–3, ¶6].",
    },
    "1.3": {
        "printed_main_idea": "Colonists united in protest against the Stamp Act, forcing the British Parliament to repeal the unpopular law.",
        "exemplar_central_idea": "When Parliament passed the Stamp Act of 1765 taxing all colonial paper goods, colonists united through Patrick Henry's resolutions, the Sons of Liberty, the Stamp Act Congress, and boycotts until Britain repealed the law in 1766.",
        "scaffolded_central_idea_stem": "When Parliament passed the _________________________ of 1765 taxing paper items, colonists united through groups like the _________________________, the Stamp Act Congress, and boycotts, forcing Parliament to _________________________ the law in 1766.",
        "word_bank": ["Stamp Act", "Sons of Liberty", "Patrick Henry", "boycott", "repeal", "Declaratory Act"],
        "subheadings": [
            {
                "name": "A NEW TAX ON PAPER (p. 182)",
                "gist": "Parliament passed the Stamp Act in 1765 requiring colonists to buy an official British stamp on legal documents, newspapers, and playing cards.",
                "cause": "Parliament passed the **Stamp Act of 1765**, requiring an official government stamp on all colonial paper items (wills, newspapers, playing cards).",
                "effect": "Unlike earlier trade duties, this direct internal tax affected almost every colonist and sparked immediate outrage.",
                "say_something_q": "What did the Stamp Act of 1765 tax, and why did it anger so many colonists?",
                "cloze_stmt": "In 1765, Parliament passed the _________________________, which required colonists to buy an official tax stamp for all paper goods, including legal documents and newspapers.",
                "citation": '[p. 182, ¶1–2]',
            },
            {
                "name": "COLONIAL RESISTANCE AND REPEAL (pp. 182–183)",
                "gist": "Patrick Henry, the Sons of Liberty, the Stamp Act Congress, and widespread boycotts pressured Parliament to repeal the Stamp Act in 1766, though Parliament passed the Declaratory Act.",
                "cause": "Patrick Henry passed resolutions in Virginia, the **Sons of Liberty** protested in the streets, 9 colonies met at the **Stamp Act Congress**, and merchants organized a **boycott** of British goods.",
                "effect": "British merchants lost money and pressured Parliament to **repeal** the Stamp Act in 1766, though Parliament immediately passed the **Declaratory Act** claiming full authority over the colonies.",
                "say_something_q": "How did the Sons of Liberty, the Stamp Act Congress, and colonial boycotts convince Parliament to repeal the Stamp Act in 1766?",
                "cloze_stmt": "Colonial protests led by the _________________________ and a widespread _________________________ of British goods forced Parliament to repeal the Stamp Act in 1766, though it passed the _________________________ Act to assert its authority.",
                "citation": '[pp. 182–183, ¶3–6]',
            },
        ],
        "perspectives": {
            "side_a_label": "British Parliament (Declaratory Act of 1766)",
            "side_a_point": "Repealed the Stamp Act only because boycotts hurt British trade, while passing the Declaratory Act stating Parliament had total authority to make laws for the colonies [p. 183].",
            "side_b_label": "Patrick Henry, Sons of Liberty & Stamp Act Congress",
            "side_b_point": "Insisted that only colonial assemblies had the right to tax colonists and used petitions and boycotts to resist unjust taxation [pp. 182–183].",
        },
        "reading_check_a": "Colonists opposed the Stamp Act through legislative resolutions (Patrick Henry), street protests by the Sons of Liberty, petitions from the Stamp Act Congress, and boycotts of British goods [pp. 182–183].",
        "skill_q2_a": "Boycotts reduced British merchants' sales and profits, leading British business owners to pressure Parliament to repeal the Stamp Act in 1766 [p. 183].",
        "word_meaning_q3_a": "To 'repeal' means to officially cancel or revoke a law, as Parliament did with the Stamp Act in 1766 [p. 183].",
        "critical_viewing_a": "The skull-and-crossbones anti-Stamp Act emblem shows that colonial printers viewed the Stamp Act as the 'death' of a free press and colonial liberty [p. 182].",
    },
    "1.4": {
        "printed_main_idea": "Benjamin Franklin served as a colonial spokesperson in London and warned Parliament that colonists would never submit to internal taxes without representation.",
        "exemplar_central_idea": "Testifying before Parliament in 1766, Benjamin Franklin defended colonial self-taxation and warned that British troops enforcing the Stamp Act would find no rebellion—Wait, they would actually create one.",
        "scaffolded_central_idea_stem": "When _________________________ testified before Parliament in 1766, he explained that colonists had lost respect for Britain and warned that sending troops to enforce the _________________________ would cause a rebellion.",
        "word_bank": ["Benjamin Franklin", "Stamp Act", "Parliament", "rebellion", "respect"],
        "subheadings": [
            {
                "name": "BENJAMIN FRANKLIN TESTIFIES BEFORE PARLIAMENT (pp. 184–185)",
                "gist": "In February 1766, Benjamin Franklin answered 174 questions before Parliament, explaining why colonists rejected the Stamp Act.",
                "cause": "Parliament questioned Benjamin Franklin in London in 1766 about whether colonists would pay the Stamp Act if it were moderated.",
                "effect": "Franklin declared colonists would never pay it unless forced by arms, warning that soldiers sent to enforce it would not find a rebellion, 'they may indeed make one.'",
                "say_something_q": "What warning did Benjamin Franklin give Parliament about sending soldiers to enforce the Stamp Act?",
                "cloze_stmt": "Testifying before Parliament in 1766, _________________________ warned that British soldiers sent to enforce the Stamp Act would not find a rebellion, but might _________________________ one.",
                "citation": '[pp. 184–185, ¶1–4]',
            },
        ],
        "perspectives": {
            "side_a_label": "Members of Parliament Questioning Franklin",
            "side_a_point": "Asked why colonists refused to pay a small stamp tax when British troops protected them [p. 184].",
            "side_b_label": "Benjamin Franklin (Colonial Agent)",
            "side_b_point": "Explained that colonists gladly taxed themselves through their own assemblies, but would never submit to taxes imposed without their consent [pp. 184–185].",
        },
        "reading_check_a": "Franklin told Parliament that colonial attitudes toward Britain had changed from deep respect to resentment because of new taxes and laws passed without colonial representation [pp. 184–185].",
        "skill_q2_a": "Franklin's testimony helped convince Parliament that enforcing the Stamp Act by force would backfire and trigger a rebellion, leading to its repeal [p. 185].",
        "word_meaning_q3_a": "Franklin meant that colonists were not currently rebelling, but using military force to collect the tax would provoke an armed uprising [p. 185].",
        "critical_viewing_a": "The illustration of Franklin before the House of Commons highlights his role as the leading diplomatic voice defending colonial rights in London [pp. 184–185].",
    },
    "2.1": {
        "printed_main_idea": "The Townshend Acts sparked new colonial boycotts, the formation of the Daughters of Liberty, and appeals to John Locke's ideas of natural rights.",
        "exemplar_central_idea": "When Parliament passed the Townshend Acts of 1767 taxing everyday imports and authorizing writs of assistance, colonists drew on John Locke's philosophy of natural rights and organized widespread boycotts led by the Daughters of Liberty.",
        "scaffolded_central_idea_stem": "In response to the _________________________ of 1767, colonists cited John Locke's ideas of _________________________ and organized boycotts supported by the _________________________.",
        "word_bank": ["Townshend Acts", "writs of assistance", "Daughters of Liberty", "John Locke", "natural rights", "boycott"],
        "subheadings": [
            {
                "name": "THE TOWNSHEND ACTS AND WRITS OF ASSISTANCE (p. 186)",
                "gist": "In 1767, Parliament passed the Townshend Acts taxing glass, paper, paint, lead, and tea, and used writs of assistance to search colonial property.",
                "cause": "Parliament passed the **Townshend Acts (1767)** placing duties on imported glass, lead, paint, paper, and tea, and allowed customs officers to use **writs of assistance**.",
                "effect": "Colonists viewed the import duties as disguised taxes and protested that writs of assistance violated their rights by allowing searches without specific warrants.",
                "say_something_q": "What did the Townshend Acts of 1767 tax, and why did colonists object to writs of assistance?",
                "cloze_stmt": "The _________________________ of 1767 taxed imports like glass, paper, and tea, while _________________________ allowed customs officers to search colonial ships and homes.",
                "citation": '[p. 186, ¶1–3]',
            },
            {
                "name": "BOYCOTTS AND NATURAL RIGHTS (pp. 186–187)",
                "gist": "The Daughters of Liberty made homespun goods to support boycotts, while Patriots used John Locke's ideas of natural rights and consent of the governed to challenge British rule.",
                "cause": "Colonial leaders organized boycotts of British imports, the **Daughters of Liberty** wove homespun cloth, and thinkers cited **John Locke's** natural rights.",
                "effect": "Locke's argument that government requires the **consent of the governed** and must protect life, liberty, and property gave colonists a powerful philosophical justification for protest.",
                "say_something_q": "How did the Daughters of Liberty and John Locke's ideas of natural rights strengthen colonial resistance to the Townshend Acts?",
                "cloze_stmt": "The _________________________ supported boycotts by weaving homespun cloth, while Patriots used philosopher _________________________'s idea that government must protect natural rights.",
                "citation": '[pp. 186–187, ¶4–6]',
            },
        ],
        "perspectives": {
            "side_a_label": "Charles Townshend & British Customs Officials",
            "side_a_point": "Argued external duties on imported goods were legal regulation of trade and used writs of assistance to crack down on colonial smuggling [p. 186].",
            "side_b_label": "Daughters of Liberty & Enlightenment Patriots",
            "side_b_point": "Boycotted British goods and argued from John Locke that any tax or search without the consent of the governed violated natural rights [pp. 186–187].",
        },
        "reading_check_a": "The Townshend Acts taxed imported glass, lead, paint, paper, and tea and authorized writs of assistance; colonists responded with boycotts and homespun goods made by the Daughters of Liberty [pp. 186–187].",
        "skill_q2_a": "John Locke argued that all people possess natural rights to life, liberty, and property, and that government power comes from the consent of the governed—ideas colonists used to argue Parliament's taxes were unjust [p. 187].",
        "word_meaning_q3_a": "A 'writ of assistance' was a legal document functioning as a general search warrant allowing British customs officials to search any ship or building for smuggled goods [p. 186].",
        "critical_viewing_a": "Colonial women spinning cloth and brewing herbal tea showed how the Daughters of Liberty turned everyday household choices into effective economic resistance [p. 187].",
    },
    "2.2": {
        "printed_main_idea": "Growing tensions between Bostonians and British soldiers erupted into violence in the Boston Massacre of 1770.",
        "exemplar_central_idea": "In March 1770, rising hostility between Boston colonists and British troops erupted into the Boston Massacre, killing Crispus Attucks and four others, which Samuel Adams and Paul Revere used as propaganda while John Adams defended the soldiers in court.",
        "scaffolded_central_idea_stem": "On March 5, 1770, tensions in Boston led to the _________________________, where five colonists including _________________________ were killed, an event Patriots used as anti-British propaganda.",
        "word_bank": ["Boston Massacre", "Crispus Attucks", "Paul Revere", "Samuel Adams", "John Adams", "committees of correspondence"],
        "subheadings": [
            {
                "name": "VIOLENCE IN BOSTON (p. 188)",
                "gist": "On March 5, 1770, a confrontation between an angry Boston crowd and British soldiers resulted in soldiers firing and killing five colonists, including Crispus Attucks.",
                "cause": "On March 5, 1770, a crowd of Boston colonists insulted and threw snowballs and ice at British soldiers guarding the Customs House.",
                "effect": "In the confusion, British soldiers fired into the crowd, killing five people—including dockworker **Crispus Attucks**—in what became known as the **Boston Massacre**.",
                "say_something_q": "What happened outside the Boston Customs House on March 5, 1770, and who was Crispus Attucks?",
                "cloze_stmt": "On March 5, 1770, British soldiers fired into a crowd in the _________________________, killing five colonists including _________________________, a dockworker of African and Native American descent.",
                "citation": '[p. 188, ¶1–3]',
            },
            {
                "name": "PROPAGANDA AND TRIAL (p. 189)",
                "gist": "Paul Revere's engraving and Samuel Adams's committees of correspondence rallied colonial outrage, while John Adams defended the soldiers to prove colonial fairness.",
                "cause": "**Paul Revere** created a dramatic engraving of the shooting, **Samuel Adams** organized **committees of correspondence**, and **John Adams** agreed to defend the soldiers in court.",
                "effect": "The engraving fueled anti-British anger across the colonies, while John Adams won acquittal for most soldiers to show colonists believed in the rule of law.",
                "say_something_q": "How did Paul Revere's response to the Boston Massacre differ from John Adams's response?",
                "cloze_stmt": "While _________________________'s engraving stirred outrage against Britain, lawyer _________________________ defended the British soldiers in court to show colonists valued fair trials.",
                "citation": '[p. 189, ¶1–4]',
            },
        ],
        "perspectives": {
            "side_a_label": "Paul Revere & Samuel Adams (Patriot Propaganda)",
            "side_a_point": "Portrayed the shooting as a deliberate, unprovoked 'massacre' of peaceful citizens by British troops to unite the colonies against British rule [p. 189].",
            "side_b_label": "John Adams (Defense Attorney at the Trial)",
            "side_b_point": "Argued that even unpopular British soldiers deserved a fair trial under the law and that the soldiers had acted in self-defense against an unruly crowd [p. 189].",
        },
        "reading_check_a": "The Boston Massacre occurred when tensions between Boston civilians and British soldiers boiled over on March 5, 1770, leaving Crispus Attucks and four others dead [p. 188].",
        "skill_q2_a": "Paul Revere's engraving showed Captain Preston ordering troops to fire in an orderly line at peaceful citizens, omitting the crowd throwing snowballs and ice at the soldiers [p. 189].",
        "word_meaning_q3_a": "Committees of correspondence were networks organized by Samuel Adams to share news and coordinate colonial responses to British actions [p. 189].",
        "critical_viewing_a": "Paul Revere's engraving 'The Bloody Massacre' depicts British soldiers firing in formation at helpless townspeople, shaping public opinion against Britain [p. 189].",
    },
    "2.3": {
        "printed_main_idea": "The Boston Tea Party led Parliament to pass the Coercive Acts, which colonists called the Intolerable Acts.",
        "exemplar_central_idea": "To protest the Tea Act of 1773, the Sons of Liberty staged the Boston Tea Party by dumping 342 chests of tea into Boston Harbor, prompting Parliament to punish Massachusetts with the Coercive (Intolerable) Acts of 1774.",
        "scaffolded_central_idea_stem": "In December 1773, the Sons of Liberty protested the _________________________ by staging the _________________________, which led Parliament to punish Massachusetts with the _________________________ Acts.",
        "word_bank": ["Tea Act", "Boston Tea Party", "East India Company", "Coercive Acts", "Intolerable Acts", "Boston Harbor"],
        "subheadings": [
            {
                "name": "THE TEA ACT AND BOSTON TEA PARTY (pp. 190–191)",
                "gist": "In 1773, Parliament passed the Tea Act giving the British East India Company a monopoly, prompting the Sons of Liberty to dump 342 chests of tea into Boston Harbor.",
                "cause": "Parliament passed the **Tea Act of 1773**, giving the British **East India Company** control over the colonial tea trade while keeping the tax on tea.",
                "effect": "On December 16, 1773, the **Sons of Liberty** disguised themselves as Native Americans, boarded three ships, and dumped 342 chests of tea in the **Boston Tea Party**.",
                "say_something_q": "Why did colonists oppose the Tea Act of 1773 even though it made tea cheaper, and what happened on December 16, 1773?",
                "cloze_stmt": "To protest the _________________________ of 1773, members of the Sons of Liberty boarded ships on December 16, 1773, and dumped 342 chests of tea in the _________________________.",
                "citation": '[pp. 190–191, ¶1–3]',
            },
            {
                "name": "THE COERCIVE (INTOLERABLE) ACTS (p. 191)",
                "gist": "Outraged by the destroyed tea, King George III and Parliament passed the Coercive Acts in 1774 to close Boston Harbor and place Massachusetts under military control.",
                "cause": "King George III and Parliament were furious over the destruction of the tea and wanted to punish Massachusetts until the tea was paid for.",
                "effect": "In 1774, Parliament passed the **Coercive Acts** (called the **Intolerable Acts** by colonists), closing Boston Harbor, limiting town meetings, and placing Boston under military rule.",
                "say_something_q": "How did Parliament punish Massachusetts in 1774, and why did colonists call these laws the 'Intolerable Acts'?",
                "cloze_stmt": "In 1774, Parliament punished Boston by passing the _________________________ Acts (which colonists called the _________________________ Acts), closing Boston Harbor until the ruined tea was paid for.",
                "citation": '[p. 191, ¶4–6]',
            },
        ],
        "perspectives": {
            "side_a_label": "Sons of Liberty (Boston Tea Party)",
            "side_a_point": "Viewed the Tea Act as a trick to make colonists accept taxation without representation and destroyed 342 chests of tea as a peaceful political protest [p. 191].",
            "side_b_label": "King George III & Parliament (Coercive Acts)",
            "side_b_point": "Saw the Boston Tea Party as illegal destruction of property and passed the Coercive Acts to force Massachusetts into submission [p. 191].",
        },
        "reading_check_a": "Colonists objected to the Tea Act because it gave the British East India Company an unfair monopoly and kept the tax on tea without colonial representation [p. 191].",
        "skill_q2_a": "Instead of isolating Massachusetts, the harsh Intolerable Acts outraged other colonies, who sent food and supplies to Boston and united in support [p. 191].",
        "word_meaning_q3_a": "'Coercive' means using force or threats to make people obey; colonists called them 'Intolerable' because they were too harsh to endure [p. 191].",
        "critical_viewing_a": "The painting of the Boston Tea Party shows disguised colonists methodically dumping tea chests into the harbor while crowds watch from the wharf [pp. 190–191].",
    },
    "2.4": {
        "printed_main_idea": "Artifacts at the Museum of the American Revolution preserve the everyday objects and symbols used by colonists during the revolutionary era.",
        "exemplar_central_idea": "Through preserved artifacts like the Liberty Tree tavern sign, colonial newspapers, and Washington's headquarters tent, the Museum of the American Revolution shows how ordinary people experienced the struggle for independence.",
        "scaffolded_central_idea_stem": "The Museum of the American Revolution preserves historical artifacts such as _________________________ to help visitors understand how colonists united for independence.",
        "word_bank": ["artifacts", "Liberty Tree", "Museum of the American Revolution", "primary sources"],
        "subheadings": [
            {
                "name": "CURATING HISTORY: MUSEUM OF THE AMERICAN REVOLUTION (pp. 192–193)",
                "gist": "Located in Philadelphia, the Museum of the American Revolution displays artifacts like the Liberty Tree sign and George Washington's war tent.",
                "cause": "Historians and curators collected authentic objects, weapons, documents, and George Washington's field tent from the Revolutionary era.",
                "effect": "These physical artifacts allow modern students and visitors to see how ordinary colonists organized protests and fought for independence.",
                "say_something_q": "How do physical artifacts in the Museum of the American Revolution help historians understand the colonial protest movement?",
                "cloze_stmt": "In Philadelphia, the _________________________ preserves artifacts like the Liberty Tree sign and George Washington's tent.",
                "citation": '[pp. 192–193, ¶1–3]',
            },
        ],
        "perspectives": {
            "side_a_label": "Patriot Symbols (Liberty Tree)",
            "side_a_point": "Served as gathering places where colonists met to protest British taxes and share news [p. 192].",
            "side_b_label": "Museum Curators Today",
            "side_b_point": "Preserve objects from diverse participants—Patriots, Loyalists, women, and African Americans—to tell the full story of the Revolution [pp. 192–193].",
        },
        "reading_check_a": "Curators preserve objects like the Liberty Tree sign and Washington's tent to connect visitors with the real experiences of Revolutionary Americans [pp. 192–193].",
        "skill_q2_a": "Physical artifacts provide concrete primary-source evidence of what people wore, carried, and valued during historical events [pp. 192–193].",
        "word_meaning_q3_a": "To 'curate' means to select, organize, and care for historical items in a museum collection [p. 192].",
        "critical_viewing_a": "The preserved artifacts illustrate the transition from tavern protests to organized military campaigns [pp. 192–193].",
    },
    "3.1": {
        "printed_main_idea": "Colonial leaders met at the First Continental Congress in 1774 while local militias and Minutemen prepared for possible armed conflict.",
        "exemplar_central_idea": "In response to the Intolerable Acts, delegates from 12 colonies met at the First Continental Congress in 1774 to petition King George III and expand boycotts, while colonial militias and Minutemen stockpiled weapons for war.",
        "scaffolded_central_idea_stem": "In 1774, delegates from 12 colonies met at the _________________________ to petition the king and boycott British goods, while citizen soldiers called _________________________ trained to fight at a minute's notice.",
        "word_bank": ["First Continental Congress", "Patrick Henry", "Minutemen", "militias", "Philadelphia", "Intolerable Acts"],
        "subheadings": [
            {
                "name": "THE FIRST CONTINENTAL CONGRESS (p. 194)",
                "gist": "In September 1774, 55 delegates from 12 colonies met in Philadelphia at the First Continental Congress to demand the repeal of the Intolerable Acts.",
                "cause": "To respond to the Intolerable Acts, 55 delegates from 12 colonies (all except Georgia) met in Philadelphia in September 1774 for the **First Continental Congress**.",
                "effect": "Delegates petitioned King George III to respect their rights, halted trade with Britain, and urged each colony to train its own **militia**.",
                "say_something_q": "What three main actions did the delegates at the First Continental Congress take in 1774?",
                "cloze_stmt": "Meeting in Philadelphia in 1774, the _________________________ sent a petition to King George III, expanded colonial boycotts, and urged colonies to prepare their _________________________.",
                "citation": '[p. 194, ¶1–3]',
            },
            {
                "name": "MILITIAS AND MINUTEMEN PREPARE (pp. 194–195)",
                "gist": "Patrick Henry declared 'Give me liberty, or give me death!' while New England militias and Minutemen stored gunpowder and trained in Concord.",
                "cause": "King George III rejected the Congress's petition, and **Patrick Henry** urged Virginia to arm itself ('Give me liberty, or give me death!').",
                "effect": "New England towns trained **Minutemen**—volunteer soldiers ready to fight at a minute's notice—and stored military supplies in towns like Concord, Massachusetts.",
                "say_something_q": "Who were the Minutemen, and what did Patrick Henry mean when he declared, 'I am not a Virginian, but an American'?",
                "cloze_stmt": "_________________________ declared 'Give me liberty, or give me death!' while New England volunteer soldiers called _________________________ trained to defend their towns at a minute's notice.",
                "citation": '[pp. 194–195, ¶4–6]',
            },
        ],
        "perspectives": {
            "side_a_label": "Moderate Delegates at the First Continental Congress",
            "side_a_point": "Hoped King George III would repeal the Intolerable Acts peacefully once he read their petition and felt the impact of trade boycotts [p. 194].",
            "side_b_label": "Patrick Henry & New England Minutemen",
            "side_b_point": "Believed war with Britain was unavoidable and that colonies had to unite as Americans and arm their militias immediately [pp. 194–195].",
        },
        "reading_check_a": "The First Continental Congress petitioned the king to repeal the Intolerable Acts, banned trade with Britain, and called on each colony to train militias [p. 194].",
        "skill_q2_a": "Patrick Henry's statement 'I am not a Virginian, but an American' showed that colonists were uniting across colony lines behind a shared national identity [p. 194].",
        "word_meaning_q3_a": "'Minutemen' were colonial militia members who boasted they could be ready to march and fight at just a minute's notice [p. 195].",
        "critical_viewing_a": "The painting of Patrick Henry addressing the Virginia convention captures the emotional intensity of Patriots calling for armed defense of liberty [p. 195].",
    },
    "3.2": {
        "printed_main_idea": "On the night of April 18, 1775, Paul Revere, William Dawes, and Samuel Prescott rode through the Massachusetts countryside to warn that British troops were marching toward Concord.",
        "exemplar_central_idea": "When British General Thomas Gage sent 700 troops on April 18, 1775, to seize colonial weapons in Concord, two lanterns in the Old North Church signaled Paul Revere and William Dawes to ride through the night and alert the Minutemen.",
        "scaffolded_central_idea_stem": "On April 18, 1775, when British General _________________________ sent troops across the Charles River toward Concord, _________________________ and William Dawes rode through the night to warn the colonial militias.",
        "word_bank": ["Paul Revere", "William Dawes", "Samuel Prescott", "Thomas Gage", "Old North Church", "Concord"],
        "subheadings": [
            {
                "name": "TWO IF BY SEA (p. 196)",
                "gist": "General Thomas Gage ordered 700 British soldiers to march secretly to Concord, prompting two signal lanterns to be hung in Boston's Old North Church.",
                "cause": "In April 1775, British General **Thomas Gage** ordered 700 troops to march from Boston to **Concord** to seize colonial gunpowder and arrest Samuel Adams and John Hancock.",
                "effect": "Patriot lookouts hung **two lanterns** in the steeple of the **Old North Church** ('one if by land, two if by sea') to signal that British troops were crossing the Charles River by boat.",
                "say_something_q": "What was General Thomas Gage's secret plan in April 1775, and what did the two lanterns in the Old North Church mean?",
                "cloze_stmt": "When General _________________________ sent 700 soldiers to seize colonial weapons in Concord, Patriots hung two lanterns in the _________________________ to show troops were crossing by water.",
                "citation": '[p. 196, ¶1–3]',
            },
            {
                "name": "THE MIDNIGHT RIDE (pp. 196–197)",
                "gist": "Paul Revere and William Dawes warned Lexington and Samuel Adams, and after Revere was detained by a British patrol, Samuel Prescott carried the warning to Concord.",
                "cause": "**Paul Revere** and **William Dawes** rode along separate routes to **Lexington** to warn Samuel Adams, John Hancock, and local Minutemen.",
                "effect": "Although a British patrol detained Revere after Lexington, fellow rider **Samuel Prescott** escaped and reached **Concord** in time to alert the militia.",
                "say_something_q": "How did Paul Revere, William Dawes, and Samuel Prescott work together to make sure the warning reached both Lexington and Concord?",
                "cloze_stmt": "_________________________ and William Dawes warned Samuel Adams and John Hancock in Lexington, and rider _________________________ escaped a British patrol to warn Concord.",
                "citation": '[pp. 196–197, ¶4–6]',
            },
        ],
        "perspectives": {
            "side_a_label": "General Thomas Gage (British Commander)",
            "side_a_point": "Attempted a secret nighttime march on April 18, 1775, to confiscate Patriot weapons at Concord before a full rebellion could start [p. 196].",
            "side_b_label": "Midnight Riders (Revere, Dawes & Prescott)",
            "side_b_point": "Used an organized alarm network of church lanterns and horseback riders to alert every town along the road before the British arrived [pp. 196–197].",
        },
        "reading_check_a": "General Gage sent troops to arrest Patriot leaders Samuel Adams and John Hancock in Lexington and destroy colonial military supplies stored in Concord [p. 196].",
        "skill_q2_a": "Using two lanterns in the Old North Church and multiple riders on different roads ensured that even when Revere was captured, Samuel Prescott still reached Concord [pp. 196–197].",
        "word_meaning_q3_a": "The signal 'one if by land, two if by sea' referred to whether British troops marched out of Boston by land or rowed across the Charles River [p. 196].",
        "critical_viewing_a": "The map of the Midnight Ride traces the separate routes of Revere and Dawes converging at Lexington and Prescott's final dash to Concord [p. 197].",
    },
    "3.3": {
        "printed_main_idea": "The first battles of the American Revolution took place at Lexington and Concord on April 19, 1775.",
        "exemplar_central_idea": "On April 19, 1775, the American Revolution began when an unknown 'shot heard round the world' sparked gunfire at Lexington and colonial Minutemen forced British troops to retreat from Concord's North Bridge all the way back to Boston.",
        "scaffolded_central_idea_stem": "On April 19, 1775, the first battles of the Revolutionary War broke out at _________________________ and _________________________, where Minutemen forced the British army to retreat back to Boston.",
        "word_bank": ["Lexington", "Concord", "John Parker", "North Bridge", "shot heard round the world", "retreat"],
        "subheadings": [
            {
                "name": "CONFRONTATION AT LEXINGTON (p. 198)",
                "gist": "At dawn on April 19, 1775, Captain John Parker's 70 Minutemen faced 700 British soldiers on Lexington Green when the 'shot heard round the world' was fired.",
                "cause": "At dawn on April 19, 1775, about 70 Minutemen led by Captain **John Parker** stood on **Lexington Green** facing 700 British troops.",
                "effect": "Someone fired an unknown first shot—the **'shot heard round the world'**—and British soldiers fired a volley that killed 8 Minutemen and wounded 10.",
                "say_something_q": "What happened at Lexington Green at dawn on April 19, 1775, and why is that first gunshot called the 'shot heard round the world'?",
                "cloze_stmt": "At dawn on April 19, 1775, Captain _________________________ and 70 Minutemen faced British troops at _________________________, where the 'shot heard round the world' killed 8 colonists.",
                "citation": '[p. 198, ¶1–3]',
            },
            {
                "name": "FIGHTING AT CONCORD AND RETREAT (pp. 198–199)",
                "gist": "Finding most weapons hidden in Concord, British troops fought militiamen at the North Bridge and suffered heavy casualties from colonial sharpshooters on the march back to Boston.",
                "cause": "British troops marched on to **Concord**, where women and militia had already hidden most weapons, and clashed with hundreds of militiamen at **Concord's North Bridge**.",
                "effect": "Thousands of colonial militiamen fired from behind stone walls and trees along the 16-mile retreat to Boston, inflicting over 250 British casualties.",
                "say_something_q": "Why did the British march to Concord fail, and how did colonial militiamen turn the British return to Boston into a costly retreat?",
                "cloze_stmt": "After a battle at Concord's _________________________, colonial militiamen fired from behind trees and stone walls as the British retreated to Boston, causing over 250 British casualties.",
                "citation": '[pp. 198–199, ¶4–6]',
            },
        ],
        "perspectives": {
            "side_a_label": "Captain John Parker & Colonial Minutemen",
            "side_a_point": "Stood their ground to defend their towns and used guerrilla tactics—firing from behind trees, fences, and stone walls—to drive the British back to Boston [pp. 198–199].",
            "side_b_label": "British Redcoats Marching from Concord",
            "side_b_point": "Expected poorly trained militia to scatter, but found most weapons hidden and suffered heavy losses on the 16-mile retreat to Boston [p. 199].",
        },
        "reading_check_a": "At Lexington, 8 Minutemen were killed when gunfire erupted on the town green; at Concord, militiamen fought back at the North Bridge and ambushed the British column all the way back to Boston [pp. 198–199].",
        "skill_q2_a": "Ralph Waldo Emerson called it the 'shot heard round the world' because the battle at Lexington and Concord launched the American Revolution and inspired democratic movements worldwide [p. 198].",
        "word_meaning_q3_a": "A 'retreat' is a military withdrawal away from enemy forces, as the British troops were forced to do from Concord back to Boston [p. 199].",
        "critical_viewing_a": "The battle painting shows Minutemen and British regulars exchanging fire at close range, marking the point of no return between Britain and the colonies [pp. 198–199].",
    },
    "3.4": {
        "printed_main_idea": "Concord's Old North Bridge stands preserved today at Minute Man National Historical Park to commemorate the spot where colonial militia first fired back at British soldiers.",
        "exemplar_central_idea": "Preserved within Minute Man National Historical Park, Concord's North Bridge and the Minute Man statue honor the April 19, 1775 battle where colonists were ordered for the first time to fire upon British troops.",
        "scaffolded_central_idea_stem": "At Concord's _________________________, preserved today in Minute Man National Historical Park, colonial officers first ordered militiamen to return fire against British soldiers.",
        "word_bank": ["North Bridge", "Concord", "Minute Man statue", "Ralph Waldo Emerson"],
        "subheadings": [
            {
                "name": "AMERICAN PLACES: NORTH BRIDGE (pp. 200–201)",
                "gist": "Concord's North Bridge and Daniel Chester French's Minute Man statue memorialize the April 19, 1775 clash where militia pushed back British soldiers.",
                "cause": "At the North Bridge on April 19, 1775, Major John Buttrick ordered colonial militiamen, 'Fire, fellow soldiers, for God's sake, fire!'",
                "effect": "The battle became a symbol of American resistance and is memorialized today by the reconstructed bridge and the **Minute Man statue** inscribed with Ralph Waldo Emerson's poem.",
                "say_something_q": "Why is the fight at Concord's North Bridge considered a historic turning point compared to Lexington earlier that morning?",
                "cloze_stmt": "Unlike at Lexington, at Concord's _________________________ colonial officers deliberately ordered militiamen to fire back at British troops.",
                "citation": '[pp. 200–201, ¶1–3]',
            },
        ],
        "perspectives": {
            "side_a_label": "Lexington Green (Dawn, April 19, 1775)",
            "side_a_point": "Outnumbered Minutemen were ordered not to fire unless fired upon and suffered 8 deaths in a brief skirmish [p. 198, p. 200].",
            "side_b_label": "Concord's North Bridge (Later That Morning)",
            "side_b_point": "Hundreds of organized militiamen returned fire under direct orders and forced British regulars to retreat [pp. 200–201].",
        },
        "reading_check_a": "North Bridge is the site where colonial militia first fought back under orders and forced British soldiers to retreat on April 19, 1775 [pp. 200–201].",
        "skill_q2_a": "Monuments like the Minute Man statue and preserved battlefields help future generations understand the physical geography and sacrifices of 1775 [pp. 200–201].",
        "word_meaning_q3_a": "Commemorate means to honor and preserve the memory of an important historical event or person [p. 200].",
        "critical_viewing_a": "The photograph of North Bridge and the Minute Man statue shows a citizen-farmer leaving his plow with musket in hand to defend his community [pp. 200–201].",
    },
    "4.1": {
        "printed_main_idea": "In 1775, the Second Continental Congress formed the Continental Army under George Washington while Patriots captured Fort Ticonderoga and fought fiercely at Bunker Hill.",
        "exemplar_central_idea": "Meeting in May 1775, the Second Continental Congress sent the Olive Branch Petition as a final peace effort while appointing George Washington to lead the new Continental Army, even as Patriots seized cannons at Fort Ticonderoga and proved their resolve at the Battle of Bunker Hill.",
        "scaffolded_central_idea_stem": "In 1775, the Second Continental Congress sent the _________________________ to seek peace while naming _________________________ to command the Continental Army, and Patriots proved they could fight the British at the Battle of _________________________.",
        "word_bank": ["Second Continental Congress", "Continental Army", "George Washington", "Olive Branch Petition", "Fort Ticonderoga", "Bunker Hill"],
        "subheadings": [
            {
                "name": "SECOND CONTINENTAL CONGRESS AND TICONDEROGA (p. 202)",
                "gist": "In May 1775, the Second Continental Congress created the Continental Army under George Washington and sent the Olive Branch Petition, while Ethan Allen and Benedict Arnold captured Fort Ticonderoga.",
                "cause": "After Lexington and Concord, the **Second Continental Congress** met in Philadelphia in May 1775, while **Ethan Allen**'s Green Mountain Boys and **Benedict Arnold** attacked **Fort Ticonderoga**.",
                "effect": "Congress formed the **Continental Army** under **George Washington** and sent the **Olive Branch Petition** to King George III, while Patriots captured heavy British cannons at Ticonderoga.",
                "say_something_q": "How did the Second Continental Congress prepare for war while still trying to make peace in 1775?",
                "cloze_stmt": "The Second Continental Congress appointed _________________________ to lead the Continental Army and sent the _________________________ Petition for peace, while Ethan Allen captured cannons at Fort _________________________.",
                "citation": '[p. 202, ¶1–4]',
            },
            {
                "name": "THE BATTLE OF BUNKER HILL (p. 203)",
                "gist": "In June 1775, colonial militia on Breed's Hill repelled two British assaults before running out of ammunition at the Battle of Bunker Hill, proving Patriots could stand up to the British army.",
                "cause": "In June 1775, colonial militia fortified **Breed's Hill** (near **Bunker Hill**) overlooking Boston, and British troops charged uphill three times.",
                "effect": "Short on gunpowder ('Don't fire until you see the whites of their eyes'), colonists retreated on the third charge, but inflicted over 1,000 British casualties and King George rejected the Olive Branch Petition.",
                "say_something_q": "Why did Patriots consider the Battle of Bunker Hill a moral victory even though the British ultimately took the hill?",
                "cloze_stmt": "At the Battle of _________________________ (fought on Breed's Hill), colonial militia held off two British charges and inflicted over 1,000 British casualties before running low on gunpowder.",
                "citation": '[p. 203, ¶1–4]',
            },
        ],
        "perspectives": {
            "side_a_label": "War Preparations (Continental Army, Ticonderoga, Bunker Hill)",
            "side_a_point": "Appointed George Washington commander, seized artillery at Fort Ticonderoga, and fought British regulars on Breed's Hill [pp. 202–203].",
            "side_b_label": "Peace Effort (The Olive Branch Petition)",
            "side_b_point": "Pledged loyalty to King George III and asked him to protect colonial rights peacefully—which the king refused to read, declaring the colonies in open rebellion [pp. 202–203].",
        },
        "reading_check_a": "The Second Continental Congress created the Continental Army, appointed George Washington as its commander, authorized printing paper money, and sent the Olive Branch Petition to King George III [p. 202].",
        "skill_q2_a": "Capturing Fort Ticonderoga gave the Patriots heavy cannons they badly needed, and the Battle of Bunker Hill proved colonial militia could stand up to professional British troops [pp. 202–203].",
        "word_meaning_q3_a": "An 'olive branch' is an ancient symbol of peace; the Olive Branch Petition was the colonists' final peaceful attempt to avoid full-scale war with Britain [p. 202].",
        "critical_viewing_a": "The painting of the Battle of Bunker Hill shows colonial militiamen firing down from earthen fortifications on Breed's Hill against advancing rows of British Redcoats [p. 203].",
    },
    "4.2": {
        "printed_main_idea": "Glacial hills and peninsulas around Boston Harbor gave colonial forces critical high-ground advantages during the siege of Boston.",
        "exemplar_central_idea": "Shaped by ancient glaciers, the steep hills called drumlins surrounding Boston—such as Breed's Hill, Bunker Hill, and Dorchester Heights—gave whoever controlled the high ground command over Boston Harbor.",
        "scaffolded_central_idea_stem": "Steep glacial hills called _________________________, including Breed's Hill and Dorchester Heights, gave colonial forces a military advantage by overlooking _________________________.",
        "word_bank": ["drumlins", "glaciers", "Breed's Hill", "Bunker Hill", "Dorchester Heights", "high ground"],
        "subheadings": [
            {
                "name": "GEOLOGY IN HISTORY: HOW GEOLOGY SHAPES THE BATTLEFIELD (pp. 204–205)",
                "gist": "Glaciers formed steep hills called drumlins around Boston Harbor, making Breed's Hill, Bunker Hill, and Dorchester Heights strategic military positions.",
                "cause": "Ice Age glaciers left behind steep, elongated hills called **drumlins** on the Charlestown and Dorchester peninsulas overlooking Boston Harbor.",
                "effect": "Controlling this high ground allowed militiamen on Breed's Hill to fire down on advancing British troops and later allowed cannons on **Dorchester Heights** to threaten the British fleet.",
                "say_something_q": "How did glacial hills (drumlins) around Boston affect the outcome of military clashes in 1775 and 1776?",
                "cloze_stmt": "Steep hills formed by glaciers, known as _________________________, gave soldiers on Breed's Hill and Dorchester Heights a commanding view over Boston Harbor.",
                "citation": '[pp. 204–205, ¶1–3]',
            },
        ],
        "perspectives": {
            "side_a_label": "Defenders on the High Ground (Patriots)",
            "side_a_point": "Could see enemy movements across the harbor and fire down from behind fortifications while enemy soldiers struggled up steep slopes [pp. 204–205].",
            "side_b_label": "Attackers at Water Level (British Troops & Fleet)",
            "side_b_point": "Faced exhausting uphill marches carrying heavy gear at Bunker Hill and were vulnerable to cannon fire from Dorchester Heights [pp. 204–205].",
        },
        "reading_check_a": "Drumlins—steep hills formed by glaciers—created natural high ground around Boston Harbor that gave defenders a major tactical advantage [pp. 204–205].",
        "skill_q2_a": "Boston's narrow neck and surrounding peninsulas allowed the Continental Army to bottle up British forces inside the city and control the harbor from the hills [pp. 204–205].",
        "word_meaning_q3_a": "A 'drumlin' is an elongated, steep-sided hill formed by glacial drift [p. 204].",
        "critical_viewing_a": "The 3D terrain map of Boston Harbor clearly shows how Charlestown (Bunker/Breed's Hill) and Dorchester Heights tower directly above the harbor and city [pp. 204–205].",
    },
    "4.3": {
        "printed_main_idea": "Washington's capture of Boston and Thomas Paine's pamphlet Common Sense convinced many colonists that it was time to declare independence from Great Britain.",
        "exemplar_central_idea": "In early 1776, George Washington forced the British to evacuate Boston by placing Fort Ticonderoga's cannons on Dorchester Heights, while Thomas Paine's bestselling pamphlet Common Sense persuaded thousands of colonists to support complete independence.",
        "scaffolded_central_idea_stem": "In early 1776, George Washington forced the British out of Boston using cannons from _________________________, while _________________________'s pamphlet *Common Sense* convinced colonists to declare independence.",
        "word_bank": ["Henry Knox", "Fort Ticonderoga", "Dorchester Heights", "Thomas Paine", "Common Sense", "Loyalists"],
        "subheadings": [
            {
                "name": "THE BRITISH EVACUATE BOSTON (p. 206)",
                "gist": "Colonel Henry Knox hauled 59 cannons 300 miles from Fort Ticonderoga to Boston, allowing Washington to fortify Dorchester Heights and force the British to evacuate in March 1776.",
                "cause": "Colonel **Henry Knox** dragged 59 heavy cannons 300 miles over snow and ice from **Fort Ticonderoga**, and Washington placed them on **Dorchester Heights** overlooking Boston.",
                "effect": "Realizing the cannons could destroy his ships, British General William Howe evacuated 9,000 British soldiers and 1,000 **Loyalists** from Boston to Canada in March 1776.",
                "say_something_q": "How did Henry Knox and George Washington force the British army to evacuate Boston in March 1776 without a major battle?",
                "cloze_stmt": "After Colonel _________________________ hauled cannons 300 miles from Fort Ticonderoga, Washington placed them on _________________________, forcing the British to evacuate Boston in March 1776.",
                "citation": '[p. 206, ¶1–3]',
            },
            {
                "name": "THOMAS PAINE'S COMMON SENSE (pp. 206–207)",
                "gist": "In January 1776, Thomas Paine published Common Sense in plain language, attacking monarchy and convincing thousands of undecided colonists to support independence.",
                "cause": "In January 1776, **Thomas Paine** published a 47-page pamphlet titled ***Common Sense***, written in plain, powerful language for ordinary readers.",
                "effect": "*Common Sense* sold some 500,000 copies, condemned rule by kings as tyranny, and persuaded undecided colonists and Congress delegates that it was time to part with Britain.",
                "say_something_q": "Why was Thomas Paine's pamphlet *Common Sense* so persuasive to ordinary colonists in 1776?",
                "cloze_stmt": "In January 1776, _________________________ published the pamphlet _________________________, arguing in plain language that colonists should break away from British monarchy.",
                "citation": '[pp. 206–207, ¶4–6]',
            },
        ],
        "perspectives": {
            "side_a_label": "Thomas Paine (*Common Sense*, January 1776)",
            "side_a_point": "Argued in plain language that hereditary monarchy was corrupt, an island should not rule a continent, and America should form an independent republic [pp. 206–207].",
            "side_b_label": "Loyalists (Colonists Loyal to King George III)",
            "side_b_point": "Remained loyal to the British Crown, feared chaos without British protection, and fled Boston with General Howe's troops in March 1776 [p. 206].",
        },
        "reading_check_a": "Henry Knox hauled cannons from Fort Ticonderoga to Boston, and Washington positioned them on Dorchester Heights, forcing the British fleet and army to evacuate Boston in March 1776 [p. 206].",
        "skill_q2_a": "Unlike legalistic pamphlets written for educated elites, Thomas Paine wrote *Common Sense* in direct, everyday language that ordinary farmers and workers could read and understand [pp. 206–207].",
        "word_meaning_q3_a": "'Loyalists' were American colonists who remained loyal to King George III and opposed independence from Great Britain [p. 206].",
        "critical_viewing_a": "The portrait of Thomas Paine and title page of *Common Sense* highlight how the printed word mobilized public opinion across all 13 colonies [p. 207].",
    },
    "4.4": {
        "printed_main_idea": "On July 4, 1776, the Continental Congress adopted the Declaration of Independence, written primarily by Thomas Jefferson.",
        "exemplar_central_idea": "Drafted by Thomas Jefferson and adopted by the Continental Congress on July 4, 1776, the Declaration of Independence proclaimed that all people have unalienable rights to life, liberty, and the pursuit of happiness and listed colonial grievances against King George III to justify forming a free nation.",
        "scaffolded_central_idea_stem": "Written primarily by _________________________ and adopted on _________________________, the Declaration of Independence stated that government must protect _________________________ rights and listed grievances against King George III.",
        "word_bank": ["Thomas Jefferson", "July 4, 1776", "Declaration of Independence", "unalienable rights", "Richard Henry Lee", "consent of the governed"],
        "subheadings": [
            {
                "name": "MOVING TOWARD INDEPENDENCE (p. 208)",
                "gist": "In June 1776, Richard Henry Lee proposed independence, and Congress appointed a committee led by Thomas Jefferson to draft the formal declaration.",
                "cause": "In June 1776, Virginia delegate **Richard Henry Lee** introduced a resolution declaring that the colonies 'are, and of right ought to be, free and independent States.'",
                "effect": "Congress appointed a five-member committee—including John Adams, Benjamin Franklin, and **Thomas Jefferson**—and chose Jefferson to write the **Declaration of Independence**.",
                "say_something_q": "What did Richard Henry Lee propose in June 1776, and who was chosen to write the draft of the Declaration of Independence?",
                "cloze_stmt": "After _________________________ proposed that the colonies be free and independent states, Congress chose _________________________ to write the Declaration of Independence.",
                "citation": '[p. 208, ¶1–3]',
            },
            {
                "name": "IDEALS AND ADOPTION OF THE DECLARATION (pp. 208–209)",
                "gist": "Adopted on July 4, 1776, the Declaration asserted unalienable rights and consent of the governed, listed grievances against King George III, and declared the United States independent.",
                "cause": "Drawing on John Locke, Jefferson wrote that all people have **unalienable rights** (life, liberty, and the pursuit of happiness) and listed specific grievances against King George III.",
                "effect": "On **July 4, 1776**, Congress approved the Declaration of Independence, turning the colonial protest into a war to establish an independent nation—though women, Native Americans, and enslaved African Americans were initially left out of its promises.",
                "say_something_q": "What are the main sections of the Declaration of Independence, and why was signing it dangerous for the delegates?",
                "cloze_stmt": "Approved on _________________________, the Declaration proclaimed that people have _________________________ rights (life, liberty, and the pursuit of happiness) and that governments derive power from the consent of the governed.",
                "citation": '[pp. 208–209, ¶4–7]',
            },
        ],
        "perspectives": {
            "side_a_label": "Preamble & Philosophy of Natural Rights",
            "side_a_point": "States that 'all men are created equal' with unalienable rights to life, liberty, and the pursuit of happiness, and that people may alter or abolish a government that destroys these rights [pp. 208–209].",
            "side_b_label": "List of Grievances Against King George III",
            "side_b_point": "Proves that King George III established 'an absolute Tyranny' over the colonies by imposing taxes without consent, quartering troops, and ignoring colonial petitions [p. 209].",
        },
        "reading_check_a": "The two main goals of the Declaration of Independence were to state the philosophical ideals of natural rights/consent of the governed and to list specific grievances against King George III justifying independence [pp. 208–209].",
        "skill_q2_a": "Signing the Declaration was considered treason against Great Britain; if the Patriots lost the war, every signer risked being hanged [p. 209].",
        "word_meaning_q3_a": "An 'unalienable right' is a fundamental natural right granted by the Creator that cannot be lawfully taken away by any government [p. 208].",
        "critical_viewing_a": "John Trumbull's painting 'Declaration of Independence' shows the drafting committee (Jefferson, Adams, Franklin, Sherman, Livingston) presenting the document to John Hancock and Congress [pp. 208–209].",
    },
    "4.5": {
        "printed_main_idea": "Primary source documents from the Revolutionary era reveal how diverse Americans—including enslaved people and women—appealed to the ideals of liberty and equality.",
        "exemplar_central_idea": "Comparing the Declaration of Independence with petitions by enslaved African Americans and letters like Abigail Adams's 'Remember the Ladies' shows that the ideals of 1776 immediately inspired excluded groups to demand freedom and equality.",
        "scaffolded_central_idea_stem": "Primary sources from the Revolutionary era show that the ideals of liberty in the _________________________ inspired enslaved African Americans and women like _________________________ to call for equal rights.",
        "word_bank": ["Declaration of Independence", "Abigail Adams", "natural rights", "petitions", "equality"],
        "subheadings": [
            {
                "name": "DOCUMENT-BASED QUESTION: DECLARATIONS OF FREEDOM (pp. 210–211)",
                "gist": "Historical documents from the 1770s show how Patriots, women, and enslaved African Americans used the language of natural rights to argue for freedom.",
                "cause": "The Declaration of Independence proclaimed universal ideals that 'all men are created equal' and possess unalienable rights to liberty.",
                "effect": "Enslaved African Americans petitioned colonial legislatures for emancipation and women like Abigail Adams urged leaders to 'Remember the Ladies' in the new code of laws.",
                "say_something_q": "How did excluded groups use the arguments of the Declaration of Independence to challenge inequality in the colonies?",
                "cloze_stmt": "Comparing primary sources shows that the language of _________________________ in the Declaration of Independence inspired abolitionist petitions and calls for women's rights.",
                "citation": '[pp. 210–211, Documents 1–4]',
            },
        ],
        "perspectives": {
            "side_a_label": "Continental Congress (1776 Declaration)",
            "side_a_point": "Focused on political independence from Great Britain while leaving colonial slavery and legal restrictions on women intact [pp. 210–211].",
            "side_b_label": "Freedom Petitioners & Abigail Adams",
            "side_b_point": "Pointed out the contradiction between demanding liberty from Britain while denying freedom and representation to enslaved people and women at home [pp. 210–211].",
        },
        "reading_check_a": "The primary sources share a central theme: that liberty and natural rights belong to all human beings and cannot justly be denied [pp. 210–211].",
        "skill_q2_a": "Both the Declaration and the freedom petitions argue that people have a natural right to freedom and that unjust power violates moral and natural law [pp. 210–211].",
        "word_meaning_q3_a": "A Document-Based Question (DBQ) requires analyzing multiple historical primary sources to build an evidence-based claim [p. 210].",
        "critical_viewing_a": "Analyzing the historical documents side-by-side reveals how the rhetoric of 1776 sparked ongoing movements for equality in American history [pp. 210–211].",
    },
}


# ─────────────────────────────────────────────────────────────────────────────
# DYNAMIC KNOWLEDGE FALLBACK FOR SECTIONS IN CHAPTERS 1–4 & 6–17
# ─────────────────────────────────────────────────────────────────────────────

NON_BLUE_SUBHEADINGS_REGEX = re.compile(
    r"\b(FUENTE[S]?\s+PRIMARIA[S]?|PRIMARY\s+SOURCE[S]?|DRAW\s+CONCLUSIONS|SACAR\s+CONCLUSIONES|"
    r"IDENTIFY\s+PROBLEMS|IDENTIFICAR\s+IDEAS|E\s*VALUATE|DESCRIBE|CONSTRUCTED\s+RESPONSE|"
    r"CRITICAL\s+VIEWING|VISI[ÓO]N\s+CR[ÍI]TICA|OBSERVACI[ÓO]N\s+CR[ÍI]TICA|READING\s+CHECK|"
    r"COMPROBAR\s+LA\s+LECTURA|INTERPRETAR\s+MAPAS|SINTETIZAR|THINK\s+LIKE\s+A\s+GEOGRAPHER|"
    r"FORM\s+AND\s+SUPPORT\s+OPINIONS|MAKE\s+PREDICTIONS|ANALYZE\s+VISUALS|ANALYZE\s+LANGUAGE\s+USE|MAKE\s+CONNECTIONS)\b",
    re.IGNORECASE,
)


def _normalize_inline_text(text: str) -> str:
    """Collapses internal newlines/tabs into single spaces so text never splits markdown tables or callouts."""
    if not text:
        return ""
    cleaned = re.sub(r"\s+", " ", str(text)).strip()
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    return cleaned


def _table_cell_safe(text: str) -> str:
    """Guarantees a markdown table cell string contains zero literal newlines or unescaped pipes."""
    if not text:
        return ""
    return re.sub(r"[\r\n]+", " ", str(text)).strip()


def _clean_word_truncate(text: str, max_len: int = 40) -> str:
    """Safely truncates text at a whole word boundary, never splitting mid-word."""
    if not text:
        return ""
    clean = _normalize_inline_text(re.sub(r"\[.*?\]", "", text)).rstrip(".,;:")
    if len(clean) <= max_len:
        return clean
    truncated = clean[:max_len]
    last_space = truncated.rfind(" ")
    if last_space > 15:
        truncated = truncated[:last_space]
    return truncated.rstrip(".,;:")


def build_dynamic_section_knowledge(
    section_meta: Dict[str, Any],
    markdown_text: str = "",
    lang: str = "en",
) -> Dict[str, Any]:
    """
    Constructs a 100% passage-grounded knowledge object for any section
    directly from its extracted subheadings, paragraphs, printed Main Idea, and built-in questions.
    Supports both English and Spanish passage extraction.
    """
    sec_code = str(section_meta["section_code"])
    if lang == "en" and section_meta["chapter_num"] == 5 and sec_code in CHAPTER_5_KNOWLEDGE_BASE:
        return CHAPTER_5_KNOWLEDGE_BASE[sec_code]

    is_es = (lang == "es")
    fallback_mi = (
        "Los acontecimientos históricos marcaron el desarrollo y los conflictos de la nación."
        if is_es else
        "Historical developments shaped the growth and conflicts of the nation."
    )
    printed_mi = _normalize_inline_text(section_meta.get("printed_main_idea") or fallback_mi)
    vocab_list = [v["word"] for v in section_meta.get("official_vocab", [])][:6]

    # Parse subheadings and first paragraphs from markdown_text
    sh_blocks = re.findall(
        r"####\s+\d+\.\s+([\s\S]+?)\s+\((?:p\.|pág\.)\s*(\d+)\)\n(.*?)(?=(?:\n####\s+\d+\.|\n---|\Z))",
        markdown_text or "",
        flags=re.DOTALL,
    )
    subheadings = []
    for sh_title, sh_pg, sh_body in sh_blocks:
        clean_title = _normalize_inline_text(sh_title)
        if NON_BLUE_SUBHEADINGS_REGEX.search(clean_title):
            continue

        paras = [
            _normalize_inline_text(re.sub(r"^\*\*\[¶\d+\]\*\*\s*", "", p.strip()))
            for p in sh_body.strip().split("\n\n")
            if p.strip()
        ]
        first_sent = re.split(r"(?<=[.!?])\s+", paras[0])[0] if paras else clean_title
        second_sent = re.split(r"(?<=[.!?])\s+", paras[1])[0] if len(paras) > 1 else first_sent

        if is_es:
            subheadings.append({
                "name": f"{clean_title} (pág. {sh_pg})",
                "gist": first_sent,
                "cause": first_sent,
                "effect": second_sent,
                "say_something_q": f"¿Cuál es el acontecimiento histórico más importante explicado en '{clean_title}' en la página {sh_pg}?",
                "cloze_stmt": f"Bajo *{clean_title}* (pág. {sh_pg}), el texto explica que _________________________________________________________",
                "citation": f'[pág. {sh_pg}, "{clean_title}", ¶1–2]',
            })
        else:
            subheadings.append({
                "name": f"{clean_title} (p. {sh_pg})",
                "gist": first_sent,
                "cause": first_sent,
                "effect": second_sent,
                "say_something_q": f"What is the most important historical development explained under '{clean_title}' on page {sh_pg}?",
                "cloze_stmt": f"Under *{clean_title}* (p. {sh_pg}), the text explains that _________________________________________________________",
                "citation": f'[p. {sh_pg}, "{clean_title}", ¶1–2]',
            })
        if len(subheadings) >= 2:
            break

    if not subheadings:
        pp_label = f"págs. {section_meta['printed_pages']}" if is_es else f"pp. {section_meta['printed_pages']}"
        if is_es:
            subheadings = [
                {
                    "name": f"{section_meta['title'].upper()} ({pp_label})",
                    "gist": printed_mi,
                    "cause": f"Acontecimientos históricos fundamentales descritos en las páginas {section_meta['printed_pages']}.",
                    "effect": printed_mi,
                    "say_something_q": f"¿Cuál es el acontecimiento histórico central explicado en las páginas {section_meta['printed_pages']}?",
                    "cloze_stmt": f"En las páginas {section_meta['printed_pages']}, la lectura explica que _________________________________________________________",
                    "citation": f"[{pp_label}, ¶1–2]",
                }
            ]
        else:
            subheadings = [
                {
                    "name": f"{section_meta['title'].upper()} ({pp_label})",
                    "gist": printed_mi,
                    "cause": f"Key historical developments described on pages {section_meta['printed_pages']}.",
                    "effect": printed_mi,
                    "say_something_q": f"What is the central historical development explained on pages {section_meta['printed_pages']}?",
                    "cloze_stmt": f"On pages {section_meta['printed_pages']}, the reading explains that _________________________________________________________",
                    "citation": f"[{pp_label}, ¶1–2]",
                }
            ]

    ht = section_meta.get("historical_thinking", {})
    if is_es:
        return {
            "printed_main_idea": printed_mi,
            "exemplar_central_idea": f"{printed_mi} Específicamente, {', '.join(s['name'] for s in subheadings[:2])} demuestran cómo estos acontecimientos marcaron esta época histórica.",
            "scaffolded_central_idea_stem": "La idea central de esta sección es que _________________________________________________________, lo cual tuvo importancia histórica porque _________________________________________________________",
            "word_bank": vocab_list if vocab_list else ["Término clave 1", "Término clave 2", "Idea central"],
            "subheadings": subheadings,
            "perspectives": {
                "side_a_label": f"Parte 1: {subheadings[0]['name']}",
                "side_a_point": f"{subheadings[0]['gist']} {subheadings[0]['citation']}",
                "side_b_label": f"Parte 2: {subheadings[-1]['name']}",
                "side_b_point": f"{subheadings[-1]['gist']} {subheadings[-1]['citation']}",
            },
            "reading_check_a": f"Verificar que la respuesta cite detalles explícitos de las págs. {section_meta['printed_pages']} ({ht.get('q1_reading_check', 'Verificación de lectura')}).",
            "skill_q2_a": f"Verificar que la respuesta conecte ideas de los subtítulos en las págs. {section_meta['printed_pages']} ({ht.get('q2_skill', 'Razonamiento histórico')}).",
            "word_meaning_q3_a": f"Verificar que el estudiante defina el término objetivo utilizando el contexto de las págs. {section_meta['printed_pages']} ({ht.get('q3_word_meaning', 'Significado de palabras')}).",
            "critical_viewing_a": f"Verificar que el estudiante cite evidencia visual o del mapa en las págs. {section_meta['printed_pages']}.",
            "inference": _build_default_inference_for_section(section_meta, {"subheadings": subheadings, "printed_main_idea": printed_mi}, lang="es"),
        }

    return {
        "printed_main_idea": printed_mi,
        "exemplar_central_idea": f"{printed_mi} Specifically, {', '.join(s['name'] for s in subheadings[:2])} show how these events shaped this era.",
        "scaffolded_central_idea_stem": "The central idea of this section is that _________________________________________________________, which mattered because _________________________________________________________",
        "word_bank": vocab_list if vocab_list else ["Key Term 1", "Key Term 2", "Central Idea"],
        "subheadings": subheadings,
        "perspectives": {
            "side_a_label": f"Part 1: {subheadings[0]['name']}",
            "side_a_point": f"{subheadings[0]['gist']} {subheadings[0]['citation']}",
            "side_b_label": f"Part 2: {subheadings[-1]['name']}",
            "side_b_point": f"{subheadings[-1]['gist']} {subheadings[-1]['citation']}",
        },
        "reading_check_a": f"Verify student response cites explicit details from pp. {section_meta['printed_pages']} ({ht.get('q1_reading_check', 'Reading Check')}).",
        "skill_q2_a": f"Verify student response connects ideas across subheadings on pp. {section_meta['printed_pages']} ({ht.get('q2_skill', 'Historical Thinking')}).",
        "word_meaning_q3_a": f"Verify student defines the target term using context clues on pp. {section_meta['printed_pages']} ({ht.get('q3_word_meaning', 'Word Meaning')}).",
        "critical_viewing_a": f"Verify student references specific visual/map details on pp. {section_meta['printed_pages']}.",
        "inference": _build_default_inference_for_section(section_meta, {"subheadings": subheadings, "printed_main_idea": printed_mi}, lang="en"),
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODULAR COMPONENT RENDERERS (STANDARD + SCAFFOLDED + TEACHER KEY)
# ─────────────────────────────────────────────────────────────────────────────

def _render_vocab_component(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    vocab_mode: str,
    is_scaffolded: bool,
    lang: str = "en",
) -> Tuple[str, List[str]]:
    """Renders the teacher's chosen Vocabulary block (or empty if embedded only or zero vocab)."""
    if vocab_mode in ("vocab_embedded_only", "vocab_none"):
        return "", []

    is_es = (lang == "es")
    ht = section_meta.get("historical_thinking", {})
    if vocab_mode == "vocab_word_meaning_q3" and ht.get("q3_word_meaning"):
        q3_str = ht["q3_word_meaning"]
        pg_lbl = f"pág. {section_meta['end_page']}" if is_es else f"p. {section_meta['end_page']}"
        check_title = (
            f"**Comprobación de vocabulario en contexto ({pg_lbl}):** {q3_str}"
            if is_es else
            f"**Context Vocabulary Check ({pg_lbl}):** {q3_str}"
        )
        lines = [check_title]
        if is_scaffolded:
            starter = (
                "*Inicio de oración: Según el contexto de la oración, esta palabra significa* ____________________________________"
                if is_es else
                "*Sentence Starter: Based on the context of the sentence, this word means* ____________________________________"
            )
            lines.append(starter)
        else:
            lines.append(SOLID_LINE)
        k_lbl = f"Vocabulario en contexto (#3): {kb.get('word_meaning_q3_a', '')}" if is_es else f"Context Vocab (#3): {kb.get('word_meaning_q3_a', '')}"
        return "\n".join(lines), [k_lbl]

    # Default: Compact Official Textbook Vocabulary Box (2-4 terms from glossary/spread)
    vocab_items = section_meta.get("official_vocab", [])[:3]
    if not vocab_items:
        return "", []

    if is_es:
        p1_label = "**Parte 1: Vocabulario clave de la sección en contexto** — *Revisa cada definición del libro de texto y completa la comprobación rápida en la columna derecha.*"
        c1_head = "Término clave y pág."
        c2_head = "Definición oficial del libro de texto"
        c3_head = "¿Cómo se conecta este término con esta sección? (Nota breve)"
    else:
        p1_label = "**Part 1: Key Section Vocabulary in Context** — *Review each textbook definition and complete the quick check in the right column.*"
        c1_head = "Key Term & Page"
        c2_head = "Official Textbook Definition"
        c3_head = "How does this term connect to this section? (Brief Note)"

    rows = [
        p1_label,
        f"| {c1_head} | {c2_head} | {c3_head} |",
        "| :--- | :--- | :--- |",
    ]
    key_list = []
    for v in vocab_items:
        w = v["word"]
        pg = v.get("page", section_meta["start_page"])
        pg_str = f"pág. {pg}" if is_es else f"p. {pg}"
        defn = v.get("definition") or ("Concepto histórico clave definido en la lectura." if is_es else "Key historical term defined in the reading.")
        if is_scaffolded:
            prompt_cell = (
                f"*En esta sección, **{w}** es importante porque* ..............................."
                if is_es else
                f"*In this section, **{w}** is important because* ..............................."
            )
        else:
            prompt_cell = "..........................................................................................."
        rows.append(f"| **{w}** ({pg_str}) | {defn} | {prompt_cell} |")
        if is_es:
            key_list.append(f"**{w}** ({pg_str}): {defn} — Conectado directamente con los acontecimientos de la Sección {section_meta['section_code']}.")
        else:
            key_list.append(f"**{w}** ({pg_str}): {defn} — Connected directly to events in Section {section_meta['section_code']}.")

    return "\n".join(rows), key_list


STOPWORDS_CLOZE_EN = {
    'the', 'and', 'in', 'of', 'to', 'a', 'for', 'that', 'was', 'on', 'with', 'as', 'by', 'at', 'from',
    'it', 'is', 'an', 'were', 'his', 'their', 'they', 'had', 'have', 'has', 'this', 'these', 'those',
    'be', 'been', 'being', 'but', 'not', 'or', 'all', 'any', 'some', 'one', 'two', 'other', 'into',
    'out', 'up', 'down', 'about', 'after', 'before', 'between', 'under', 'over', 'through', 'would',
    'could', 'should', 'also', 'more', 'most', 'very', 'which', 'who', 'whom', 'whose', 'when', 'where',
    'why', 'how', 'what', 'there', 'here', 'them', 'him', 'her', 'its', 'our', 'your', 'my', 'you',
    'we', 'he', 'she', 'so', 'then', 'than', 'such', 'no', 'nor', 'too', 'can', 'will', 'just', 'did',
    'does', 'do', 'made', 'make', 'many', 'much', 'even', 'still', 'began', 'found', 'called', 'well',
    'back', 'while', 'along', 'around', 'near', 'way', 'part', 'long', 'new', 'only', 'own', 'both',
    'soon', 'fact', 'read', 'tell', 'show', 'shows', 'shown', 'view', 'look', 'looks', 'take', 'took'
}

STOPWORDS_CLOZE_ES = {
    'el', 'la', 'los', 'las', 'un', 'una', 'unos', 'unas', 'de', 'del', 'al', 'en', 'y', 'e', 'o', 'u',
    'a', 'que', 'para', 'por', 'con', 'sin', 'sobre', 'entre', 'tras', 'hacia', 'hasta', 'desde',
    'se', 'su', 'sus', 'como', 'no', 'si', 'ya', 'muy', 'mas', 'más', 'pero', 'sino', 'aunque',
    'este', 'esta', 'estos', 'estas', 'ese', 'esa', 'esos', 'esas', 'aquel', 'aquella', 'aquellos',
    'todo', 'toda', 'todos', 'todas', 'otro', 'otra', 'otros', 'otras', 'mismo', 'misma', 'mismos',
    'cada', 'mucho', 'mucha', 'muchos', 'muchas', 'poco', 'poca', 'pocos', 'pocas', 'tanto', 'tanta',
    'era', 'eran', 'fue', 'fueron', 'habia', 'había', 'habian', 'habían', 'es', 'son', 'ser', 'estar',
    'sido', 'estado', 'tenia', 'tenía', 'tenian', 'tenían', 'tener', 'hacer', 'hecho', 'decir', 'dicho',
    'cuando', 'donde', 'dónde', 'quien', 'quién', 'quienes', 'quiénes', 'cual', 'cuál', 'cuales',
    'esto', 'eso', 'aquello', 'parte', 'forma', 'manera', 'tiempo', 'año', 'años', 'vez', 'veces',
    'bien', 'tambien', 'también', 'ademas', 'además', 'segun', 'según'
}


def get_section_comprehension_questions(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    lang: str = "en",
    selected_paragraphs: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """
    Returns exactly two high-yield, standards-aligned comprehension questions for the section reading passage.
    Curated cause-and-effect and synthesis questions targeting the core conflict (Subheading 1)
    and the resolution/outcome (Subheading 2).
    Includes authentic student sentence starters, paragraph locator hints, and exemplar answers in both EN and ES.
    """
    is_es = (lang == "es")
    sec_code = str(section_meta.get("section_code", ""))
    ch_num = section_meta.get("chapter_num")
    subs = [s for s in kb.get("subheadings", []) if not NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", ""))][:2]

    # Special curated handling for Primary Source: Declaration of Independence
    is_doi = (sec_code.upper() == "DOI" or ch_num == 18)
    if is_doi:
        sel_nums = selected_paragraphs or [1, 2]
        has_natural_rights = any(p in [1, 2] for p in sel_nums)
        has_grievances = any(3 <= p <= 29 for p in sel_nums)
        has_resolution = any(p in [30, 31, 32] for p in sel_nums)

        if is_es:
            if has_natural_rights and (has_grievances or has_resolution):
                q1 = {
                    "prompt": "¿Según la Declaración, cuáles son los derechos inalienables y de dónde obtienen los gobiernos sus justos poderes?",
                    "starter": "La Declaración explica que los derechos inalienables son... y los gobiernos obtienen sus justos poderes del...",
                    "hint": "[Manual de ciudadanía, págs. R3–R4, ¶2]",
                    "exemplar": "La Declaración afirma que entre los derechos inalienables están la Vida, la Libertad y la búsqueda de la Felicidad [págs. R3–R4, ¶2]. Los gobiernos derivan sus justos poderes del consentimiento de los gobernados, y el pueblo tiene el derecho de alterarlo o abolirlo si destruye estos fines [pág. R4, ¶2].",
                }
                if has_resolution:
                    q2 = {
                        "prompt": "¿Qué poderes específicos reclamaron los nuevos Estados Unidos como estados independientes y qué comprometieron los firmantes para apoyar la Declaración?",
                        "starter": "Como estados libres e independientes, declararon pleno poder para... y comprometieron mutuamente sus...",
                        "hint": "[Manual de ciudadanía, pág. R6, ¶32]",
                        "exemplar": "Los Estados Unidos declararon tener plena autoridad para hacer la guerra, concertar la paz, concertar alianzas y establecer comercio [pág. R6, ¶32]. Con firme confianza en la divina Providencia, comprometieron mutuamente sus vidas, sus fortunas y su sagrado honor [pág. R6, ¶32].",
                    }
                else:
                    q2 = {
                        "prompt": "¿Qué abusos específicos de poder o actos de tiranía cometidos por el rey Jorge III justificaron que las colonias declararan su independencia?",
                        "starter": "Los colonos justificaron su independencia señalando actos tiránicos como...",
                        "hint": "[Manual de ciudadanía, págs. R4–R6, ¶3–29]",
                        "exemplar": "Los colonos denunciaron graves abusos cometidos por el rey Jorge III, tales como imponer impuestos sin su consentimiento, acantonar tropas armadas en sus hogares, disolver legislaturas coloniales y hacer la guerra contra su propio pueblo [págs. R4–R6].",
                    }
            elif has_grievances:
                q1 = {
                    "prompt": "¿Qué agravios legislativos y judiciales llevaron a los colonos a declarar que el rey ejercía una tiranía absoluta?",
                    "starter": "Los colonos señalaron que el rey controlaba la ley y los tribunales al...",
                    "hint": "[Manual de ciudadanía, págs. R4–R5, ¶3–14]",
                    "exemplar": "Los colonos argumentaron que el rey bloqueaba leyes necesarias, hacía que los jueces dependieran únicamente de su voluntad y enviaba multitudes de oficiales para oprimir al pueblo [págs. R4–R5].",
                }
                q2 = {
                    "prompt": "¿De qué manera actos como el acantonamiento forzado de tropas y los impuestos sin consentimiento violaron los derechos coloniales?",
                    "starter": "El acantonamiento y los impuestos violaron los derechos coloniales porque...",
                    "hint": "[Manual de ciudadanía, pág. R5, ¶15–20]",
                    "exemplar": "Obligar a los ciudadanos a alojar soldados armados y pagar impuestos sin representación parlamentaria violaba directamente el consentimiento del pueblo y las garantías tradicionales del derecho constitucional inglés [pág. R5, ¶16–19].",
                }
            else:
                q1 = {
                    "prompt": "¿Según la Declaración, cuáles son los derechos inalienables y de dónde obtienen los gobiernos sus justos poderes?",
                    "starter": "La Declaración explica que los derechos inalienables son... y los gobiernos obtienen sus justos poderes del...",
                    "hint": "[Manual de ciudadanía, págs. R3–R4, ¶2]",
                    "exemplar": "La Declaración afirma que entre los derechos inalienables están la Vida, la Libertad y la búsqueda de la Felicidad [págs. R3–R4, ¶2]. Los gobiernos obtienen sus justos poderes del consentimiento de los gobernados [pág. R4, ¶2].",
                }
                q2 = {
                    "prompt": "¿Qué derecho tiene el pueblo siempre que cualquier forma de gobierno se vuelva destructiva para sus derechos?",
                    "starter": "Siempre que un gobierno se vuelve destructivo, el pueblo tiene el derecho y el deber de...",
                    "hint": "[Manual de ciudadanía, pág. R4, ¶2]",
                    "exemplar": "El pueblo tiene el derecho y el deber de alterar o abolir ese gobierno destructivo y de instituir un nuevo gobierno con salvaguardas para su futura seguridad y felicidad [pág. R4, ¶2].",
                }
        else:
            if has_natural_rights and (has_grievances or has_resolution):
                q1 = {
                    "prompt": "According to the Declaration, what are unalienable rights, and from where do governments derive their just powers?",
                    "starter": "The Declaration explains that unalienable rights are... and governments derive their just powers from...",
                    "hint": "[Citizenship Handbook, p. R4, ¶2]",
                    "exemplar": "The Declaration asserts that unalienable rights include Life, Liberty, and the pursuit of Happiness, endowed by the Creator [p. R4, ¶2]. Governments derive their just powers from the consent of the governed, and the people have the right to alter or abolish government whenever it becomes destructive of these ends [p. R4, ¶2].",
                }
                if has_resolution:
                    q2 = {
                        "prompt": "What specific powers did the new United States claim as free and independent states, and what did the signers pledge to support this Declaration?",
                        "starter": "As free and independent states, they claimed full power to... and pledged to each other their...",
                        "hint": "[Citizenship Handbook, p. R7, ¶32]",
                        "exemplar": "The United States declared full authority to levy war, conclude peace, contract alliances, and establish commerce [p. R7, ¶32]. To uphold their independence with firm reliance on divine Providence, they mutually pledged their lives, fortunes, and sacred honor [p. R7, ¶32].",
                    }
                else:
                    q2 = {
                        "prompt": "What specific abuses of power or acts of tyranny by King George III justified the American colonies in declaring their independence?",
                        "starter": "The colonists justified independence by pointing out tyrannical acts such as...",
                        "hint": "[Citizenship Handbook, pp. R5–R6, ¶3–29]",
                        "exemplar": "The colonists cited severe abuses by King George III, including imposing taxes without consent, quartering troops in colonial homes, dissolving representative legislatures, and waging war against his own people [pp. R5–R6].",
                    }
            elif has_grievances:
                q1 = {
                    "prompt": "What legislative and judicial abuses led the colonists to declare that King George III was establishing an absolute tyranny?",
                    "starter": "The colonists pointed out that the king controlled lawmaking and courts by...",
                    "hint": "[Citizenship Handbook, p. R5, ¶3–14]",
                    "exemplar": "The colonists emphasized that King George III refused assent to necessary laws, made judges dependent solely upon his will, and dispatched swarms of royal officers to harass colonists [p. R5, ¶3–12].",
                }
                q2 = {
                    "prompt": "How did acts such as quartering troops and imposing taxes without consent violate colonial rights?",
                    "starter": "Quartering troops and taxing without consent violated colonial rights because...",
                    "hint": "[Citizenship Handbook, p. R6, ¶15–20]",
                    "exemplar": "Stationing standing armies in private homes during peacetime and taxing colonists without parliamentary representation directly violated their rights as free Englishmen under the British constitution [p. R6, ¶15–19].",
                }
            else:
                q1 = {
                    "prompt": "According to the Declaration, what are unalienable rights, and from where do governments derive their just powers?",
                    "starter": "The Declaration explains that unalienable rights are... and governments derive their just powers from...",
                    "hint": "[Citizenship Handbook, p. R4, ¶2]",
                    "exemplar": "The Declaration asserts that unalienable rights include Life, Liberty, and the pursuit of Happiness, endowed by the Creator [p. R4, ¶2]. Governments derive their just powers from the consent of the governed [p. R4, ¶2].",
                }
                q2 = {
                    "prompt": "What right and duty do the people have whenever any form of government becomes destructive of their safety and happiness?",
                    "starter": "Whenever government becomes destructive, the people have the right and duty to...",
                    "hint": "[Citizenship Handbook, p. R4, ¶2]",
                    "exemplar": "Whenever any form of government becomes destructive of these ends, it is the right of the people to alter or abolish it and institute new government that provides guards for their future security [p. R4, ¶2].",
                }
        return {"q1": q1, "q2": q2}

    # Special curated handling for Ch 5 Sec 1.3: The Stamp Act
    if ch_num == 5 and sec_code == "1.3":
        if is_es:
            return {
                "q1": {
                    "prompt": "¿Qué gravaba la Ley del Timbre de 1765 y por qué provocó tanta indignación entre los colonos?",
                    "starter": "La Ley del Timbre gravaba productos de papel como... y los colonos protestaron porque...",
                    "hint": "[pág. 182, ¶2–4]",
                    "exemplar": "La Ley del Timbre exigía la compra de un sello fiscal obligatorio para todos los documentos de papel, incluidos periódicos y contratos legales [pág. 182, ¶2]. Los colonos se indignaron porque era un impuesto interno directo aprobado sin su consentimiento ni representación en el Parlamento [pág. 182, ¶4].",
                },
                "q2": {
                    "prompt": "¿Por qué el Parlamento británico se sintió obligado a revocar la Ley del Timbre en 1766?",
                    "starter": "El Parlamento se sintió obligado a revocar la ley porque los boicots coloniales provocaron...",
                    "hint": "[págs. 182–183, ¶6–7]",
                    "exemplar": "El Parlamento se vio obligado a revocar la Ley del Timbre porque los boicots comerciales organizados por los comerciantes y los Hijos de la Libertad causaron graves pérdidas a las empresas británicas [págs. 182–183, ¶6–7]. Ante la intensa presión de los propios comerciantes británicos arruinados, el Parlamento canceló la ley en 1766 [pág. 183, ¶7].",
                }
            }
        else:
            return {
                "q1": {
                    "prompt": "What did the Stamp Act of 1765 tax, and why did it spark widespread outrage across the colonies?",
                    "starter": "The Stamp Act taxed paper goods like... and colonists protested because...",
                    "hint": "[p. 182, ¶2–4]",
                    "exemplar": "The Stamp Act required colonists to purchase an official stamp on all paper goods including newspapers, legal documents, and playing cards [p. 182, ¶2]. Colonists were outraged because it was a direct internal tax imposed without their consent by a Parliament where they had no representation [p. 182, ¶4].",
                },
                "q2": {
                    "prompt": "Why did Parliament feel obligated to repeal the Stamp Act in 1766?",
                    "starter": "Parliament felt obligated to repeal the Stamp Act because colonial boycotts caused...",
                    "hint": "[pp. 182–183, ¶6–7]",
                    "exemplar": "Parliament felt obligated to repeal the Stamp Act because widespread nonimportation boycotts organized by colonial merchants and protests by the Sons of Liberty caused British businesses to lose massive profits [pp. 182–183, ¶6–7]. Facing intense pressure from hurting British merchants, Parliament canceled the act in 1766 [p. 183, ¶7].",
                }
            }

    # Curated / dynamic questions for sections with 2 subheadings
    if len(subs) >= 2:
        sh0 = subs[0]
        sh1 = subs[-1]
        cite0 = sh0.get("citation", f"[pp. {section_meta.get('printed_pages', '')}]")
        cite1 = sh1.get("citation", f"[pp. {section_meta.get('printed_pages', '')}]")
        if is_es:
            q1_p = sh0.get("say_something_q") or f"¿Cuál fue el acontecimiento o desafío principal explicado en '{sh0.get('name', '')}'?"
            q2_p = sh1.get("say_something_q") or f"¿Qué consecuencias o reacciones resultaron de lo descrito en '{sh1.get('name', '')}'?"
            ex0 = f"{sh0.get('cause', '')} {sh0.get('effect', '')}".strip() or sh0.get("gist", "Acontecimiento clave de la sección.")
            ex1 = f"{sh1.get('cause', '')} {sh1.get('effect', '')}".strip() or sh1.get("gist", "Consecuencia clave de la sección.")
            return {
                "q1": {
                    "prompt": q1_p,
                    "starter": f"{sh0.get('gist', 'El acontecimiento principal fue')} porque...",
                    "hint": cite0,
                    "exemplar": f"{ex0} {cite0}",
                },
                "q2": {
                    "prompt": q2_p,
                    "starter": f"{sh1.get('gist', 'Como resultado')} porque...",
                    "hint": cite1,
                    "exemplar": f"{ex1} {cite1}",
                }
            }
        else:
            q1_p = sh0.get("say_something_q") or f"What was the most important development explained under '{sh0.get('name', '')}'?"
            q2_p = sh1.get("say_something_q") or f"What key consequences or reactions resulted from what occurred in '{sh1.get('name', '')}'?"
            ex0 = f"{sh0.get('cause', '')} {sh0.get('effect', '')}".strip() or sh0.get("gist", "Key historical development.")
            ex1 = f"{sh1.get('cause', '')} {sh1.get('effect', '')}".strip() or sh1.get("gist", "Key historical consequence.")
            return {
                "q1": {
                    "prompt": q1_p,
                    "starter": f"{sh0.get('gist', 'The main development occurred')} because...",
                    "hint": cite0,
                    "exemplar": f"{ex0} {cite0}",
                },
                "q2": {
                    "prompt": q2_p,
                    "starter": f"{sh1.get('gist', 'As a result')} because...",
                    "hint": cite1,
                    "exemplar": f"{ex1} {cite1}",
                }
            }
    else:
        # Fallback for 1-subheading sections
        pp = section_meta.get("printed_pages", "")
        if is_es:
            return {
                "q1": {
                    "prompt": f"¿Cuál fue el acontecimiento histórico fundamental descrito en la Sección {sec_code}?",
                    "starter": "El acontecimiento fundamental descrito fue...",
                    "hint": f"[págs. {pp}]",
                    "exemplar": kb.get("printed_main_idea", "Los acontecimientos marcaron el conflicto colonial.") + f" [págs. {pp}]",
                },
                "q2": {
                    "prompt": "¿De qué manera estos hechos alteraron la relación entre las colonias y Gran Bretaña?",
                    "starter": "Estos hechos alteraron la relación colonial porque...",
                    "hint": f"[págs. {pp}]",
                    "exemplar": kb.get("exemplar_central_idea", "Las tensiones aumentaron entre los colonos y las autoridades reales.") + f" [págs. {pp}]",
                }
            }
        else:
            return {
                "q1": {
                    "prompt": f"What was the primary historical development described in Section {sec_code}?",
                    "starter": "The primary development described was...",
                    "hint": f"[pp. {pp}]",
                    "exemplar": kb.get("printed_main_idea", "Key historical developments shaped the colonial crisis.") + f" [pp. {pp}]",
                },
                "q2": {
                    "prompt": "How did these developments impact the relationship between the American colonies and Great Britain?",
                    "starter": "These developments impacted relations because...",
                    "hint": f"[pp. {pp}]",
                    "exemplar": kb.get("exemplar_central_idea", "Tensions escalated between colonists and royal authorities.") + f" [pp. {pp}]",
                }
            }


def build_whole_section_cloze_content(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    markdown_text: str = "",
    lang: str = "en",
    selected_paragraphs: Optional[List[int]] = None,
    cloze_density: str = "standard",
    compact_half_page: bool = False,
    compact_max_words: int = 165,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Extracts the full section reading passage and generates a CLOZE active reading activity:
    - Standard density: ~20 blanks across a 2-page spread (~10 per page).
    - Intensive density: ~40 blanks across a 2-page spread (~20 per page).
    - Adaptive single-page layout for 1-3 paragraphs: ~10-12 blanks.
    - Compact half-page mode (compact_half_page=True): selects the core verbatim paragraphs
      across the section's blue subheadings (~130-165 words, 7-10 blanks) so the CLOZE fits
      cleanly in a half-page slot alongside another subsection on a 2-page spread.
    Standard Edition: clean blanks, no word bank (students read textbook to find words).
    Scaffolded Edition: clean blanks with Word Bank.
    """
    is_es = (lang == "es")
    stopwords = STOPWORDS_CLOZE_ES if is_es else STOPWORDS_CLOZE_EN

    # If markdown_text is empty, attempt to read from md_file
    if not markdown_text and section_meta.get("md_file"):
        md_p = Path(section_meta["md_file"])
        if md_p.exists():
            markdown_text = md_p.read_text(encoding="utf-8")

    # Extract official vocab and high priority tokens
    vocab_words = set()
    for v in section_meta.get("official_vocab", []):
        w = v.get("word", "")
        if w:
            for subw in re.findall(r"\b[A-Za-záéíóúüñÁÉÍÓÚÜÑ0-9\'-]+\b", w):
                if len(subw) >= 4 and subw.lower() not in stopwords:
                    vocab_words.add(subw.lower())
    for w in kb.get("word_bank", []):
        for subw in re.findall(r"\b[A-Za-záéíóúüñÁÉÍÓÚÜÑ0-9\'-]+\b", w):
            if len(subw) >= 4 and subw.lower() not in stopwords:
                vocab_words.add(subw.lower())

    # Extract reading passage section
    passage_part = markdown_text or ""
    if is_es:
        if "### Lectura de la sección" in passage_part:
            passage_part = passage_part.split("### Lectura de la sección", 1)[1]
        elif "### Section Reading Passage" in passage_part:
            passage_part = passage_part.split("### Section Reading Passage", 1)[1]
        if "\n---" in passage_part:
            passage_part = passage_part.split("\n---", 1)[0]
        elif "### Preguntas" in passage_part:
            passage_part = passage_part.split("### Preguntas", 1)[0]
    else:
        if "### Section Reading Passage" in passage_part:
            passage_part = passage_part.split("### Section Reading Passage", 1)[1]
        if "\n---" in passage_part:
            passage_part = passage_part.split("\n---", 1)[0]
        elif "### Built-In" in passage_part:
            passage_part = passage_part.split("### Built-In", 1)[0]

    sh_blocks = re.findall(
        r"####\s+(\d+\.[\s\S]+?\([^\)]+\))\n(.*?)(?=(?:\n####\s+\d+\.|\n---|\Z))",
        passage_part,
        flags=re.DOTALL,
    )

    activity_sh_regex = re.compile(
        r"\b(FORM AND SUPPORT OPINIONS|MAKE PREDICTIONS|ANALYZE VISUALS|ANALYZE LANGUAGE USE|"
        r"MAKE CONNECTIONS|CURATING HISTORY|REVIEW|WRITE|THINK LIKE A GEOLOGIST|THINK LIKE A GEOGRAPHER)\b",
        re.IGNORECASE,
    )
    sidebar_artifact_regex = re.compile(
        r"^(?:The Proclamation of 1763|Territories and Colonies|La Proclamación de 1763|Territorios y colonias|"
        r"Museum of Fine Arts|Paul Revere was a father|The Sons of Liberty Bowl|Sons of Liberty Bowl Commissioned|"
        r"It is his only finished portrait|In the same year that Paul Revere|Printing Common Sense|Printing Press).*$",
        re.MULTILINE,
    )

    parsed_sections = []  # list of (sh_title, [(pnum, ptext), ...])
    total_paras = 0

    if sh_blocks:
        for sh_title, sh_body in sh_blocks:
            clean_sh = re.sub(r"\s+", " ", sh_title).strip()
            if NON_BLUE_SUBHEADINGS_REGEX.search(clean_sh) or activity_sh_regex.search(clean_sh):
                continue
            paras = sh_body.strip().split("\n\n")
            p_list = []
            for p in paras:
                p_str = p.strip()
                m = re.match(r"^\*\*\[¶(\d+)\]\*\*\s*(.*)", p_str, flags=re.DOTALL)
                if m:
                    pnum = m.group(1)
                    ptext = m.group(2).strip()
                else:
                    pnum = str(len(p_list) + 1)
                    ptext = p_str
                # Filter out map captions or sidebar artifact lines and unwrap PDF hard line breaks
                ptext = sidebar_artifact_regex.sub("", ptext).strip()
                ptext = _normalize_inline_text(ptext)
                if (
                    len(ptext) > 25
                    and not ptext.startswith("In 1767, they refused to retract")
                    and not ptext.startswith("In the same year that Paul Revere")
                    and not ptext.startswith("Copley's decision to represent")
                ):
                    p_list.append((pnum, ptext))
                    total_paras += 1
            if p_list:
                parsed_sections.append((clean_sh, p_list))
    else:
        # Fallback to kb subheadings
        for s in kb.get("subheadings", []):
            if NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", "")) or activity_sh_regex.search(s.get("name", "")):
                continue
            s_name = s.get("name", "Reading Section")
            p_text = f"{s.get('cause', '')} {s.get('effect', '')} {s.get('gist', '')}".strip()
            if p_text:
                parsed_sections.append((s_name, [("1", p_text)]))
                total_paras += 1

    if not parsed_sections:
        title = section_meta.get("title", "Section Reading")
        desc = kb.get("printed_main_idea", "Historical reading text.")
        parsed_sections.append((title, [("1", desc)]))
        total_paras = 1

    all_paras_flat = []
    for sh_idx, (sh_title, p_list) in enumerate(parsed_sections):
        for pnum, ptext in p_list:
            all_paras_flat.append((sh_idx, sh_title, pnum, ptext))

    # Declaration of Independence paragraph filtering & adaptive budgeting
    is_doi = (str(section_meta.get("section_code", "")).upper() == "DOI" or section_meta.get("chapter_num") == 18)
    if is_doi:
        if selected_paragraphs:
            sel_set = set(int(p) for p in selected_paragraphs)
            filtered = [p for p in all_paras_flat if int(p[2]) in sel_set]
            if filtered:
                all_paras_flat = filtered
        else:
            # Default selection: ¶1 (Preamble) & ¶2 (Natural Rights) per User Decision A3
            filtered = [p for p in all_paras_flat if int(p[2]) in [1, 2]]
            if filtered:
                all_paras_flat = filtered

    # Compact Half-Page CLOZE selection: choose the highest-value verbatim paragraphs across
    # blue subheadings and cap at clean sentence boundaries so the block fits cleanly in a half-page slot.
    if compact_half_page and all_paras_flat:
        def _para_vocab_score(text: str) -> int:
            low = text.lower()
            hits = sum(3 for vw in vocab_words if vw in low)
            proper = len(re.findall(r"(?<!^)\b[A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]{3,}\b", text))
            return hits + min(6, proper)

        def _trim_to_sentence_budget(text: str, word_budget: int) -> str:
            words = text.split()
            if len(words) <= word_budget:
                return text
            sents = re.split(r"(?<=[.!?])\s+", text.strip())
            kept: List[str] = []
            w_count = 0
            for sent in sents:
                sw = len(sent.split())
                if kept and (w_count + sw) > word_budget:
                    break
                kept.append(sent)
                w_count += sw
            return " ".join(kept).strip() if kept else text

        # Group by subheading index preserving reading order
        by_sh: Dict[int, List[Tuple[int, str, str, str]]] = {}
        for item in all_paras_flat:
            by_sh.setdefault(item[0], []).append(item)

        sh_order = list(by_sh.keys())[:2]
        picked_raw: List[Tuple[int, str, str, str]] = []
        if len(sh_order) >= 2:
            # Pick the richest paragraph from each of the first 2 blue subheadings
            per_sh_budget = max(55, compact_max_words // 2)
            for s_idx in sh_order:
                candidates = by_sh[s_idx]
                best_p = max(candidates, key=lambda x: (_para_vocab_score(x[3]), min(110, len(x[3].split()))))
                trimmed = _trim_to_sentence_budget(best_p[3], per_sh_budget)
                picked_raw.append((best_p[0], best_p[1], best_p[2], trimmed))
        else:
            # Single subheading: keep up to 2 paragraphs in chronological order within word budget
            cands = by_sh[sh_order[0]]
            remaining_words = compact_max_words
            for item in cands[:2]:
                if remaining_words < 35 and picked_raw:
                    break
                trimmed = _trim_to_sentence_budget(item[3], remaining_words)
                picked_raw.append((item[0], item[1], item[2], trimmed))
                remaining_words -= len(trimmed.split())

        if picked_raw:
            all_paras_flat = picked_raw

    total_words = sum(len(p[3].split()) for p in all_paras_flat)
    is_intensive = (cloze_density.lower() == "intensive") and not compact_half_page
    is_single_page = compact_half_page or (total_words <= 180 and len(all_paras_flat) <= 2 and not is_intensive)

    if compact_half_page:
        target_blanks = min(10, max(5, round(total_words / 17)))
    elif is_single_page:
        # 1-2 very short paragraphs: adaptive 1-page layout
        target_blanks = min(20, max(6, round(total_words / 16)))
    else:
        # Standard (20 blanks) or Intensive (40 blanks)
        target_blanks = 40 if is_intensive else 20

    if target_blanks < len(all_paras_flat):
        counts = [0] * len(all_paras_flat)
        ranked = sorted(range(len(all_paras_flat)), key=lambda i: -len(all_paras_flat[i][3].split()))
        for i in range(min(target_blanks, len(all_paras_flat))):
            counts[ranked[i]] = 1
    else:
        divisor = 17 if compact_half_page else (14 if (is_single_page and is_intensive) else (18 if is_intensive else 35))
        counts = [max(1, round(len(ptext.split()) / divisor)) for _, _, _, ptext in all_paras_flat]
        diff = target_blanks - sum(counts)
        max_iters = 1000
        idx = 0
        while diff != 0 and len(counts) > 0 and max_iters > 0:
            max_iters -= 1
            if diff > 0:
                counts[idx % len(counts)] += 1
                diff -= 1
            else:
                if counts[idx % len(counts)] > 1:
                    counts[idx % len(counts)] -= 1
                    diff += 1
                elif all(c <= 0 for c in counts):
                    break
            idx += 1

    used_words = set()
    answers_list = []  # [(word, sh_title, pnum)]
    detailed_answers = []  # [(word, sh_title, pnum, sh_idx)]
    processed_paras = {}  # (sh_idx, pnum) -> (student_ptext, exemplar_ptext)

    token_regex = re.compile(r"\b([A-Za-záéíóúüñÁÉÍÓÚÜÑ0-9\'-]+)\b")
    min_char_dist = 18 if compact_half_page else (16 if is_intensive else 25)
    blank_line = "_______________" if (is_intensive or compact_half_page) else "____________________"

    for (sh_idx, sh_title, pnum, ptext), n_blanks in zip(all_paras_flat, counts):
        tokens = list(token_regex.finditer(ptext))
        scored = []
        for m in tokens:
            w = m.group(1)
            wl = w.lower()
            if wl in stopwords or len(w) < 4 or w.isdigit() or wl in used_words:
                continue
            score = 1
            if any(wl == vw or wl.rstrip('s') == vw.rstrip('s') for vw in vocab_words):
                score += 15
            if w[0].isupper() and m.start() > 0:
                score += 4
            if len(w) >= 7:
                score += 2
            scored.append((score, m.start(), m.end(), w))

        scored.sort(key=lambda x: -x[0])
        chosen = []
        for cand in scored:
            if len(chosen) >= n_blanks:
                break
            sc, st, en, w = cand
            if w.lower() in used_words:
                continue
            if any(abs(st - c[0]) < min_char_dist for c in chosen):
                continue
            chosen.append((st, en, w))
            used_words.add(w.lower())

        # Fallback if candidates ran short due to used_words constraint across the section
        if len(chosen) < n_blanks:
            for m in tokens:
                if len(chosen) >= n_blanks:
                    break
                w = m.group(1)
                wl = w.lower()
                if wl in stopwords or len(w) < 4 or w.isdigit():
                    continue
                if any(w.lower() == c[2].lower() for c in chosen):
                    continue
                st, en = m.start(), m.end()
                if any(abs(st - c[0]) < min_char_dist for c in chosen):
                    continue
                chosen.append((st, en, w))

        # Replace words from right to left to keep string indices intact
        chosen.sort(key=lambda x: x[0], reverse=True)
        stud_text = ptext
        exem_text = ptext
        for st, en, w in chosen:
            stud_text = stud_text[:st] + blank_line + stud_text[en:]
            exem_text = exem_text[:st] + f"**{w}**" + exem_text[en:]

        # Record answers in natural reading order (left to right)
        chosen_asc = sorted(chosen, key=lambda x: x[0])
        for _, _, w in chosen_asc:
            answers_list.append((w, sh_title, pnum))
            detailed_answers.append((w, sh_title, pnum, sh_idx))

        processed_paras[(sh_idx, pnum)] = (stud_text, exem_text)

    def render_passage_page(items, is_exemplar=False, is_p2=False, ref_p1_items=None):
        blocks = []
        cur_sh = None
        for s_idx, sh_title, pnum, _ in items:
            if sh_title != cur_sh:
                cur_sh = sh_title
                label = f"### {cur_sh}"
                if is_p2 and ref_p1_items and any(prev_sh == cur_sh for _, prev_sh, _, _ in ref_p1_items):
                    label += " (Continuación)" if is_es else " (Continued)"
                blocks.append(label)
            stud_p, exem_p = processed_paras[(s_idx, pnum)]
            txt = exem_p if is_exemplar else stud_p
            blocks.append(f"**[¶{pnum}]** {txt}")
        return "\n\n".join(blocks)

    # Dynamic split to balance vertical height: P1 gets slightly more content than P2 to reserve room on P2 for the 2 comprehension questions (~9.5 units)
    if is_single_page:
        p1_items = all_paras_flat
        p2_items = []
    elif len(all_paras_flat) >= 4:
        best_cand = max(1, min(len(all_paras_flat) - 1, round(len(all_paras_flat) * 0.50)))
        best_max = 999.0
        # Evaluate split candidates around 35% - 70% of paragraphs
        cands = list(range(max(1, int(len(all_paras_flat) * 0.35)), min(len(all_paras_flat), int(len(all_paras_flat) * 0.70) + 1)))
        for c in cands:
            p1_c = all_paras_flat[:c]
            p2_c = all_paras_flat[c:]
            p1_test_md = render_passage_page(p1_c, is_exemplar=False, is_p2=False)
            p2_test_md = render_passage_page(p2_c, is_exemplar=False, is_p2=True, ref_p1_items=p1_c)
            p1_sim = f"## Title — Part 1\n> Focus\n> Word Bank Part 1\nDirections\n\n{p1_test_md}"
            p2_sim = f"## Title — Part 2\n> Word Bank Part 2\n\n{p2_test_md}\n\n### Questions\n1. Q1\n{SOLID_LINE}\n{SOLID_LINE}\n\n2. Q2\n{SOLID_LINE}\n{SOLID_LINE}"
            _, b1_c = enforce_page_budget_guardrail(sanitize_aesthetics(p1_sim), target_pages=1)
            _, b2_c = enforce_page_budget_guardrail(sanitize_aesthetics(p2_sim), target_pages=1)
            m_val = max(b1_c["final_layout_units"], b2_c["final_layout_units"])
            if m_val < best_max:
                best_max = m_val
                best_cand = c
        p1_items = all_paras_flat[:best_cand]
        p2_items = all_paras_flat[best_cand:]
    else:
        mid = max(1, len(all_paras_flat) // 2)
        p1_items = all_paras_flat[:mid]
        p2_items = all_paras_flat[mid:]

    p1_student_md = render_passage_page(p1_items, is_exemplar=False, is_p2=False)
    p2_student_md = render_passage_page(p2_items, is_exemplar=False, is_p2=True, ref_p1_items=p1_items) if p2_items else ""
    p1_exemplar_md = render_passage_page(p1_items, is_exemplar=True, is_p2=False)
    p2_exemplar_md = render_passage_page(p2_items, is_exemplar=True, is_p2=True, ref_p1_items=p1_items) if p2_items else ""

    p1_paras_set = set((s_idx, str(pn)) for s_idx, _, pn, _ in p1_items)
    p2_paras_set = set((s_idx, str(pn)) for s_idx, _, pn, _ in p2_items)

    p1_answers = [w for w, _, pn, s_idx in detailed_answers if (s_idx, str(pn)) in p1_paras_set]
    p2_answers = [w for w, _, pn, s_idx in detailed_answers if (s_idx, str(pn)) in p2_paras_set]

    p1_word_bank = sorted(list(set(p1_answers)), key=lambda s: s.lower())
    p2_word_bank = sorted(list(set(p2_answers)), key=lambda s: s.lower())
    sorted_word_bank = sorted(list(set(w for w, _, _ in answers_list)), key=lambda s: s.lower())

    keys = [
        f"{idx}. {w} ({re.sub(r'\\s*\\([^)]*\\)', '', sh).strip()}, ¶{pn})"
        for idx, (w, sh, pn) in enumerate(answers_list, 1)
    ]

    comp_qs = get_section_comprehension_questions(section_meta, kb, lang=lang, selected_paragraphs=selected_paragraphs)

    return {
        "is_single_page": is_single_page,
        "cloze_density": cloze_density,
        "target_blanks": target_blanks,
        "total_blanks": len(answers_list),
        "selected_para_nums": [int(p[2]) for p in all_paras_flat],
        "p1_student_md": p1_student_md,
        "p2_student_md": p2_student_md,
        "p1_exemplar_md": p1_exemplar_md,
        "p2_exemplar_md": p2_exemplar_md,
        "word_bank": sorted_word_bank,
        "p1_word_bank": p1_word_bank,
        "p2_word_bank": p2_word_bank,
        "keys": keys,
        "answers_list": answers_list,
        "comp_qs": comp_qs,
    }


def _render_reading_organizer_component(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    read_code: str,
    reading_mode_code: str,
    is_scaffolded: bool,
    custom_prefix: str = "",
    lang: str = "en",
) -> Tuple[str, List[str]]:
    """Renders the active reading organizer for the section."""
    is_es = (lang == "es")
    rm_obj = get_strategy_by_code(READING_MODES, reading_mode_code)
    if reading_mode_code == "mode_custom_other" and custom_prefix.strip():
        prefix = custom_prefix.strip()
    elif is_es:
        prefix = "A medida que leemos cada subtítulo,"
    else:
        prefix = rm_obj.get("directions_prefix", "As we read each subheading,")

    subs = [s for s in kb["subheadings"] if not NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", ""))][:2]
    keys = []
    pp = section_meta['printed_pages']

    dir_prefix = f"**{t('directions_label', lang=lang)}**"
    if read_code == "read_01_cause_effect":
        lines = [
            f"{dir_prefix} {t('cause_effect_directions', lang=lang, prefix=prefix, pages=pp)}",
            f"| {t('cause_header', lang=lang)} | {t('effect_header', lang=lang)} |",
            "| :--- | :--- |",
        ]
        eff_lbl = "Efecto" if is_es else "Effect"
        res_lbl = "Como resultado," if is_es else "As a result,"
        bec_lbl = "Porque" if is_es else "Because"
        for idx, sh in enumerate(subs, start=1):
            if idx % 2 == 1:
                c_cell = _table_cell_safe(f"**{idx}. {sh['name']}:** {sh['cause']}")
                if is_scaffolded:
                    e_cell = f"**{eff_lbl} {idx}:** *{res_lbl}* __________________________________________________<br>______________________________________________________"
                else:
                    e_cell = f"**{eff_lbl} {idx}:**<br>______________________________________________________<br>______________________________________________________"
                keys.append(f"Row {idx} Effect ({sh['name']}): {sh['effect']} {sh['citation']}")
            else:
                if is_scaffolded:
                    c_cell = f"**{idx}. {sh['name']}:** *{bec_lbl}* __________________________________________________<br>______________________________________________________"
                else:
                    c_cell = f"**{idx}. {sh['name']}:**<br>______________________________________________________<br>______________________________________________________"
                e_cell = _table_cell_safe(f"**{eff_lbl} {idx}:** {sh['effect']}")
                keys.append(f"Row {idx} Cause ({sh['name']}): {sh['cause']} {sh['citation']}")
            lines.append(f"| {c_cell} | {e_cell} |")
        return "\n".join(lines), keys

    elif read_code == "read_04_sequence_timeline":
        step_header = "Paso y subtítulo" if is_es else "Step & Subheading Locator"
        lines = [
            f"{dir_prefix} {t('sequence_directions', lang=lang, prefix=prefix, pages=pp)}",
            f"| {step_header} | {t('sequence_header', lang=lang)} |",
            "| :--- | :--- |",
        ]
        step_lbl = "Paso" if is_es else "Step"
        for idx, sh in enumerate(subs, start=1):
            if is_scaffolded:
                starter = _clean_word_truncate(sh["gist"], 42)
                body_cell = _table_cell_safe(f"*{starter}* ______________________________________________________<br>______________________________________________________")
            else:
                body_cell = "______________________________________________________________________<br>______________________________________________________________________"
            sh_label = _table_cell_safe(f"{step_lbl} {idx}: {sh['name']}")
            lines.append(f"| **{sh_label}** | {body_cell} |")
            keys.append(f"Step {idx} ({sh['name']}): {sh['gist']} {sh['citation']}")
        return "\n".join(lines), keys

    elif read_code == "read_05_compare_perspectives":
        persp = kb["perspectives"]
        p_hdr = "Perspectiva o grupo histórico" if is_es else "Historical Perspective / Group"
        lines = [
            f"{dir_prefix} {t('perspectives_directions', lang=lang, prefix=prefix, code=section_meta['section_code'], pages=pp)}",
            f"| {p_hdr} | {t('perspectives_header', lang=lang, pages=pp)} |",
            "| :--- | :--- |",
        ]
        if is_scaffolded:
            c1 = _table_cell_safe(f"*{_clean_word_truncate(persp['side_a_point'], 42)}* ______________________________________________________<br>______________________________________________________")
            c2 = _table_cell_safe(f"*{_clean_word_truncate(persp['side_b_point'], 42)}* ______________________________________________________<br>______________________________________________________")
        else:
            c1 = "______________________________________________________________________<br>______________________________________________________________________"
            c2 = "______________________________________________________________________<br>______________________________________________________________________"
        lines.append(f"| **1. {_table_cell_safe(persp['side_a_label'])}** | {c1} |")
        lines.append(f"| **2. {_table_cell_safe(persp['side_b_label'])}** | {c2} |")
        keys.append(f"Perspective 1 ({persp['side_a_label']}): {persp['side_a_point']}")
        keys.append(f"Perspective 2 ({persp['side_b_label']}): {persp['side_b_point']}")
        return "\n".join(lines), keys

    elif read_code == "read_03_cloze_guided":
        lines = [
            f"{dir_prefix} {t('cloze_directions', lang=lang, prefix=prefix, pages=pp)}",
        ]
        if is_scaffolded and kb.get("word_bank"):
            lines.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'])}**")
        for idx, sh in enumerate(subs, start=1):
            lines.append(f"**{idx}. {sh['name']}:** {sh['cloze_stmt']}")
            keys.append(f"Cloze {idx} ({sh['name']}): {sh['gist']} {sh['citation']}")
        return "\n".join(lines), keys

    elif read_code == "read_06_whole_section_cloze":
        raw_md = kb.get("_raw_markdown", "")
        if not raw_md and section_meta.get("md_file"):
            md_p = Path(section_meta["md_file"])
            if md_p.exists():
                raw_md = md_p.read_text(encoding="utf-8")
        cloze_data = build_whole_section_cloze_content(section_meta, kb, markdown_text=raw_md, lang=lang)
        lines = [
            f"{dir_prefix} {t('cloze_whole_section_directions_scaf' if is_scaffolded else 'cloze_whole_section_directions_std', lang=lang, prefix=prefix, pages=pp)}",
        ]
        if is_scaffolded and cloze_data.get("word_bank"):
            lines.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(cloze_data['word_bank'])}**")
        lines.append(cloze_data["p1_student_md"])
        return "\n".join(lines), cloze_data["keys"]

    else:  # read_02_say_something (Default Stop & Jot by Subheading)
        lines = [
            f"{dir_prefix} {t('say_something_directions', lang=lang, prefix=prefix)}",
        ]
        for idx, sh in enumerate(subs, start=1):
            lines.append(f"**{idx}. {sh['name']}** — *{sh['say_something_q']}*")
            if is_scaffolded:
                starter = _clean_word_truncate(sh["gist"], 40)
                s_lbl = "Inicio de oración:" if is_es else "Sentence Starter:"
                lines.append(f"*{s_lbl} {starter}* _________________________________________________________")
                lines.append(SOLID_LINE)
            else:
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
            keys.append(f"{idx}. {sh['name']}: {sh['gist']} {sh['citation']}")
        return "\n".join(lines), keys


def _build_default_inference_for_section(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    lang: str = "en",
) -> Dict[str, Any]:
    """Generates 100% passage-grounded inference prompts, clues, reasoning, and exemplars."""
    is_es = (lang == "es")
    pp = section_meta.get("printed_pages", "")
    subs = [s for s in kb.get("subheadings", []) if not NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", ""))][:2]

    if subs:
        sh0_name = subs[0]["name"]
        sh0_gist = subs[0]["gist"]
        sh0_cite = subs[0]["citation"]
        sh1_name = subs[-1]["name"] if len(subs) > 1 else sh0_name
        sh1_gist = subs[-1]["gist"] if len(subs) > 1 else sh0_gist
        sh1_cite = subs[-1]["citation"] if len(subs) > 1 else sh0_cite
    else:
        sh0_name = section_meta.get("title", "")
        sh0_gist = kb.get("printed_main_idea", "")
        sh0_cite = f"[pp. {pp}]"
        sh1_name = sh0_name
        sh1_gist = sh0_gist
        sh1_cite = sh0_cite

    sh0_clean = re.sub(r"\s*\([^)]*\)", "", sh0_name).strip()
    sh1_clean = re.sub(r"\s*\([^)]*\)", "", sh1_name).strip()

    if is_es:
        focus_q = (
            f"¿De qué manera los acontecimientos y decisiones descritos en '{sh0_clean}' influyeron directamente en lo ocurrido en '{sh1_clean}'? Explica utilizando evidencia del texto."
        )
        menu_qs = [
            {
                "lens": "Lente A (Comparar y contrastar)",
                "question": f"¿En qué se parecen o diferencian las motivaciones y acciones descritas en '{sh0_clean}' frente a las de '{sh1_clean}'?",
            },
            {
                "lens": "Lente B (Tomar postura / Importancia)",
                "question": f"¿Qué acontecimiento de esta sección tuvo un impacto más duradero: '{sh0_clean}' o '{sh1_clean}'? Explica y defiende tu postura.",
            },
            {
                "lens": "Lente C (Equidad y perspectivas)",
                "question": f"¿Fueron los resultados descritos en esta sección igualmente justos o beneficiosos para todos los grupos involucrados? ¿Quiénes salieron ganando y quiénes perdiendo? Explica.",
            },
        ]
        return {
            "focus_question": focus_q,
            "menu_questions": menu_qs,
            "clue1_source": sh0_name,
            "clue2_source": sh1_name,
            "exemplar_clue1": f"{sh0_gist} {sh0_cite}",
            "exemplar_clue2": f"{sh1_gist} {sh1_cite}",
            "exemplar_reasoning": f"Al conectar {sh0_clean} con {sh1_clean}, se observa cómo las decisiones iniciales generaron tensiones acumulativas que cambiaron la postura de los colonos frente a la autoridad británica.",
            "exemplar_conclusion": f"Basándome en la lectura de las páginas {pp}, puedo inferir que las acciones tomadas en {sh0_clean} aceleraron las divisiones expuestas en {sh1_clean}, demostrando que el conflicto colonial no surgió de un solo incidente sino de un patrón continuo de políticas restrictivas [págs. {pp}].",
            "scaffolded_clue1_hint": f"Revisa {sh0_name} para identificar un hecho o ley específica.",
            "scaffolded_clue2_hint": f"Revisa {sh1_name} para identificar un hecho o reacción específica.",
            "scaffolded_reasoning_starter": "Estos hechos demuestran que",
            "scaffolded_conclusion_starter": "Basándome en la lectura, puedo inferir que",
        }
    else:
        focus_q = (
            f"How did the events and decisions described in '{sh0_clean}' directly influence or lead to what happened in '{sh1_clean}'? Explain using evidence from the text."
        )
        menu_qs = [
            {
                "lens": "Lens A (Compare & Contrast)",
                "question": f"How do the motivations and actions in '{sh0_clean}' compare to those in '{sh1_clean}'?",
            },
            {
                "lens": "Lens B (Take a Stand / Significance)",
                "question": f"Which development in this section had a greater lasting impact on colonial history: '{sh0_clean}' or '{sh1_clean}'? Explain and defend your choice.",
            },
            {
                "lens": "Lens C (Equity & Perspectives)",
                "question": f"Were the results of the events described in this section equally beneficial or fair for everyone involved? Who gained the most, and who bore the greatest hardship? Explain.",
            },
        ]
        return {
            "focus_question": focus_q,
            "menu_questions": menu_qs,
            "clue1_source": sh0_name,
            "clue2_source": sh1_name,
            "exemplar_clue1": f"{sh0_gist} {sh0_cite}",
            "exemplar_clue2": f"{sh1_gist} {sh1_cite}",
            "exemplar_reasoning": f"Connecting {sh0_clean} to {sh1_clean} demonstrates how early imperial policies triggered unexpected resistance and created a chain reaction of colonial defiance.",
            "exemplar_conclusion": f"Based on the reading on pp. {pp}, I can infer that the policies introduced in {sh0_clean} directly intensified the conflicts seen in {sh1_clean}, showing that parliamentary enforcement had the unintended consequence of uniting colonists against British authority [pp. {pp}].",
            "scaffolded_clue1_hint": f"Look back at {sh0_name} to find 1 specific fact or policy.",
            "scaffolded_clue2_hint": f"Look back at {sh1_name} to find 1 specific reaction or outcome.",
            "scaffolded_reasoning_starter": "These details demonstrate that",
            "scaffolded_conclusion_starter": "Based on the text, I can infer that",
        }


def _render_critical_thinking_component(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    strategy_code: str,
    is_scaffolded: bool,
    lang: str = "en",
) -> Tuple[str, List[str]]:
    """
    Renders the 3-step Critical Thinking & Inference strategy component:
    - crit_01_read_and_infer_focus: 1 targeted inference prompt.
    - crit_02_read_and_infer_menu: 3-prompt choice menu (Compare & Contrast, Take a Stand, Equity & Perspectives).
    Both use Option A: 3-step structured scaffold (Clues -> Reasoning -> Inferred Claim).
    """
    is_es = (lang == "es")
    inf = kb.get("inference")
    if not inf:
        inf = _build_default_inference_for_section(section_meta, kb, lang=lang)

    subs = [s for s in kb.get("subheadings", []) if not NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", ""))][:2]
    sh0_name = inf.get("clue1_source") or (subs[0]["name"] if subs else (f"Sección {section_meta['section_code']}" if is_es else f"Section {section_meta['section_code']}"))
    sh1_name = inf.get("clue2_source") or (subs[-1]["name"] if len(subs) > 1 else sh0_name)

    keys = []
    lines = []

    if strategy_code == "crit_03_problem_solution":
        pp = section_meta.get("printed_pages", "")
        dir_prefix = f"**{t('directions_label', lang=lang)}**"
        lines = [
            f"{dir_prefix} {t('crit_prob_sol_directions', lang=lang, pages=pp)}",
            f"| {t('problem_header', lang=lang)} | {t('solution_header', lang=lang)} |",
            "| :--- | :--- |",
        ]
        sol_lbl = "Solución" if is_es else "Solution"
        prob_lbl = "Problema" if is_es else "Problem"
        sol_starter = "Para resolver o enfrentar este problema," if is_es else "To solve or address this problem,"
        prob_starter = "El problema que llevó a esta medida fue que" if is_es else "The problem that led to this action was that"

        for idx, sh in enumerate(subs, start=1):
            prob_text = _table_cell_safe(sh.get("problem") or sh.get("cause", ""))
            sol_text = _table_cell_safe(sh.get("solution") or sh.get("effect", ""))
            cite = sh.get("citation", "")
            if idx % 2 == 1:
                p_cell = _table_cell_safe(f"**{idx}. {sh['name']}:** {prob_text}")
                if is_scaffolded:
                    s_cell = f"**{sol_lbl} {idx}:** *{sol_starter}* __________________________________________________<br>______________________________________________________"
                else:
                    s_cell = f"**{sol_lbl} {idx}:**<br>______________________________________________________<br>______________________________________________________"
                keys.append(f"Row {idx} Solution ({sh['name']}): {sol_text} {cite}")
            else:
                if is_scaffolded:
                    p_cell = f"**{idx}. {sh['name']}:** *{prob_starter}* __________________________________________________<br>______________________________________________________"
                else:
                    p_cell = f"**{idx}. {sh['name']}:**<br>______________________________________________________<br>______________________________________________________"
                s_cell = _table_cell_safe(f"**{sol_lbl} {idx}:** {sol_text}")
                keys.append(f"Row {idx} Problem ({sh['name']}): {prob_text} {cite}")
            lines.append(f"| {p_cell} | {s_cell} |")

        return "\n".join(lines), keys

    if strategy_code == "crit_04_dok_questions":
        pp = section_meta.get("printed_pages", "")
        dir_prefix = f"**{t('directions_label', lang=lang)}**"
        sh0_clean = re.sub(r"\s*\([^)]*\)", "", sh0_name).strip()
        sh1_clean = re.sub(r"\s*\([^)]*\)", "", sh1_name).strip()
        dok2_q = (
            f"¿Cómo se relacionan o de qué manera los acontecimientos descritos en '{sh0_clean}' llevaron a lo que ocurrió en '{sh1_clean}'?"
            if is_es else
            f"How did the historical developments described in '{sh0_clean}' connect to or lead to what happened in '{sh1_clean}'?"
        )
        focus_q = inf.get("focus_question", "")
        menu_items = inf.get("menu_questions", [])
        if focus_q and sh0_clean not in focus_q:
            dok3_q = focus_q
        elif len(menu_items) >= 2:
            dok3_q = menu_items[1]["question"]
        elif menu_items:
            dok3_q = menu_items[0]["question"]
        else:
            dok3_q = (
                f"¿Qué acontecimiento de las páginas {pp} tuvo el impacto histórico más duradero? Defiende tu postura con evidencia específica del texto."
                if is_es else
                f"Which development on pages {pp} had the greatest lasting historical impact? Defend your claim with specific evidence from the text."
            )

        lines.append(f"{dir_prefix} {t('crit_dok_directions', lang=lang, pages=pp)}")
        lines.append("")

        # Step 1: Recall & Identify Explicit Facts
        if is_es:
            lines.append("**Paso 1: Recordar e identificar hechos explícitos:**")
        else:
            lines.append("**Step 1: Recall & Identify Explicit Facts:**")

        if is_scaffolded and kb.get("word_bank"):
            lines.append(f"*{t('word_bank_label', lang=lang)}* **{', '.join(kb['word_bank'])}**")

        for idx, sh in enumerate(subs, start=1):
            sub_letter = chr(96 + idx)
            if is_scaffolded:
                lines.append(f"- **1{sub_letter}. {sh['name']}:** {sh['cloze_stmt']}")
            else:
                lines.append(f"- **1{sub_letter}. {sh['name']}:** *{sh['say_something_q']}*")
                lines.append(DOTTED_LINE)
            keys.append(f"DOK Level 1 Recall (1{sub_letter} — {sh['name']}): {sh['gist']} {sh['citation']}")

        lines.append("")

        # Step 2: Skills & Concepts — Cause & Effect
        if is_es:
            lines.append("**Paso 2: Habilidades y conceptos — Causa y efecto:**")
            lines.append(f"> {dok2_q}")
            if is_scaffolded:
                lines.append(f"*Los acontecimientos en {sh0_clean} influyeron en {sh1_clean} porque* ______________________________________________________")
                lines.append(SOLID_LINE)
            else:
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
        else:
            lines.append("**Step 2: Skills & Concepts — Cause & Effect:**")
            lines.append(f"> {dok2_q}")
            if is_scaffolded:
                lines.append(f"*The developments in {sh0_clean} led to {sh1_clean} because* _________________________________________________________")
                lines.append(SOLID_LINE)
            else:
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)

        keys.append(f"DOK Level 2 (Skills & Concepts): {kb.get('skill_q2_a') or inf.get('exemplar_reasoning', '')}")
        lines.append("")

        # Step 3: Strategic Thinking — Claim & Text Evidence
        if is_es:
            lines.append("**Paso 3: Pensamiento estratégico — Afirmación y evidencia del texto:**")
            lines.append(f"> {dok3_q}")
            if is_scaffolded:
                lines.append(f"- **Afirmación histórica:** *Basándome en las páginas {pp}, el acontecimiento de mayor impacto fue* ____________________________________")
                lines.append("- **Evidencia del texto:** *Esto se demuestra cuando el texto explica que* _______________________________________________________")
            else:
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
        else:
            lines.append("**Step 3: Strategic Thinking — Claim & Text Evidence:**")
            lines.append(f"> {dok3_q}")
            if is_scaffolded:
                lines.append(f"- **Historical Claim:** *Based on pages {pp}, the development with the greatest lasting impact was* ____________________________________")
                lines.append("- **Text Evidence & Reasoning:** *This is proven in the reading, which states that* _________________________________________________")
            else:
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)

        keys.append(f"DOK Level 3 (Strategic Claim & Text Evidence): {inf.get('exemplar_conclusion', kb.get('exemplar_central_idea', ''))}")
        return "\n".join(lines), keys

    if strategy_code == "crit_02_read_and_infer_menu":
        # Strategy 2: Choice Menu
        lines.append(f"**{t('directions_label', lang=lang)}** {t('crit_menu_directions', lang=lang)}")
        lines.append("")

        menu_items = inf.get("menu_questions", [])
        for m in menu_items:
            lines.append(f"- [ ] **{m['lens']}:** {m['question']}")
        lines.append("")

        for idx, m in enumerate(menu_items, 1):
            keys.append(f"{m['lens']}: {m['question']}")

    else:
        # Strategy 1: Target Question (Focus)
        focus_q = inf.get("focus_question", "")
        lines.append(f"**{t('directions_label', lang=lang)}** {t('crit_focus_directions', lang=lang)}")
        lines.append("")
        q_label = "Pregunta clave de inferencia" if is_es else "Target Inference Question"
        lines.append(f"> **{q_label}:** {focus_q}")
        lines.append("")
        keys.append(f"Inference Question: {focus_q}")

    # Step 1: Text Clues
    lines.append(f"**{t('crit_step1_label', lang=lang)}:**")
    clue_lbl = "Pista" if is_es else "Clue"
    from_lbl = "de" if is_es else "from"

    if is_scaffolded:
        h1 = inf.get("scaffolded_clue1_hint") or (f"Revisa {sh0_name}" if is_es else f"Look back at {sh0_name}")
        h2 = inf.get("scaffolded_clue2_hint") or (f"Revisa {sh1_name}" if is_es else f"Look back at {sh1_name}")
        lines.append(f"- **{clue_lbl} 1 ({h1}):**\n{DOTTED_LINE}")
        lines.append(f"- **{clue_lbl} 2 ({h2}):**\n{DOTTED_LINE}")
    else:
        lines.append(f"- **{clue_lbl} 1 ({from_lbl} {sh0_name}):**\n{DOTTED_LINE}")
        lines.append(f"- **{clue_lbl} 2 ({from_lbl} {sh1_name}):**\n{DOTTED_LINE}")

    keys.append(f"Step 1 Clues: {inf.get('exemplar_clue1', '')} | {inf.get('exemplar_clue2', '')}")
    lines.append("")

    # Step 2: My Reasoning
    lines.append(f"**{t('crit_step2_label', lang=lang)}:**")
    if is_scaffolded:
        r_starter = inf.get("scaffolded_reasoning_starter", "Estos hechos demuestran que" if is_es else "These details demonstrate that")
        lines.append(f"*{r_starter}* __________________________________________________________________________________")
    else:
        lines.append(f"*{t('crit_step2_prompt', lang=lang)}*")
        lines.append("........................................................................................................................................")

    keys.append(f"Step 2 Reasoning: {inf.get('exemplar_reasoning', '')}")
    lines.append("")

    # Step 3: Inferred Conclusion
    lines.append(f"**{t('crit_step3_label', lang=lang)}:**")
    if is_scaffolded:
        c_starter = inf.get("scaffolded_conclusion_starter", "Basándome en la lectura, puedo inferir que" if is_es else "Based on the text, I can infer that")
        bec_word = "porque" if is_es else "because"
        lines.append(f"*{c_starter}* _________________________________________________________________________")
        lines.append(f"*{bec_word}* ____________________________________________________________________________________")
        lines.append(SOLID_LINE)
    else:
        lines.append(SOLID_LINE)
        lines.append(SOLID_LINE)
        lines.append(SOLID_LINE)

    keys.append(f"Step 3 Conclusion: {inf.get('exemplar_conclusion', '')}")

    return "\n".join(lines), keys


def _render_central_idea_and_anti_copycat_component(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    ci_code: str,
    pmi_code: str,
    is_scaffolded: bool,
    lang: str = "en",
) -> Tuple[str, List[str]]:
    """
    Renders the Central Idea Synthesis block combined with the selected Anti-Copycat Mode
    so students never copy the textbook's printed MAIN IDEA verbatim.
    """
    is_es = (lang == "es")
    printed_mi = kb["printed_main_idea"]
    subs = [s for s in kb["subheadings"] if not NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", ""))][:2]
    lines = []
    keys = []
    pp = section_meta['printed_pages']

    # 1. Anti-Copycat Framing Header (callout only if mode requires textbook main idea)
    if pmi_code == "pmi_01_prove_it":
        lines.extend([
            f"> **{t('prove_it_header', lang=lang, page=section_meta['start_page'])}** *\"{printed_mi}\"*",
            "",
        ])
    elif pmi_code == "pmi_03_upgrade_it":
        u_lbl = "Idea principal básica del libro de texto" if is_es else "Textbook Basic Main Idea"
        pg_lbl = f"pág. {section_meta['start_page']}" if is_es else f"p. {section_meta['start_page']}"
        lines.extend([
            f"> **{u_lbl} ({pg_lbl}):** *\"{printed_mi}\"*",
            "",
        ])

    # 2. Render specific Central Idea template
    dir_prefix = f"**{t('directions_label', lang=lang)}**"
    if ci_code == "ci_01_subheading_gist":
        lines.append(f"{dir_prefix} {t('subheading_gist_directions', lang=lang)}")
        for idx, sh in enumerate(subs, start=1):
            lines.append(f"- **{t('gist_label', lang=lang, name=sh['name'])}**\n{DOTTED_LINE}\n{DOTTED_LINE}")
            keys.append(f"Subheading {idx} Gist ({sh['name']}): {sh['gist']} {sh['citation']}")
        if is_scaffolded:
            lines.append(f"**{t('whole_section_ci_scaf_label', lang=lang)}** *{kb['scaffolded_central_idea_stem']}*")
        else:
            lines.append(f"**{t('whole_section_ci_label', lang=lang)}**")
            lines.append(SOLID_LINE)
            lines.append(SOLID_LINE)
        keys.append(f"Whole-Section Central Idea Exemplar: {kb['exemplar_central_idea']}")

    elif ci_code == "ci_02_box_and_bullets":
        if pmi_code == "pmi_01_prove_it":
            p_lbl = "Idea principal del libro a demostrar:" if is_es else "Textbook Main Idea to Prove:"
            box_prompt = f"**{p_lbl}** *{printed_mi}*"
        elif is_scaffolded:
            c_lbl = "Afirmación de la idea central:" if is_es else "Central Idea Claim:"
            box_prompt = f"**{c_lbl}** *{kb['scaffolded_central_idea_stem']}*"
        else:
            box_prompt = f"**{t('box_bullets_claim_prompt', lang=lang, pages=pp)}**<br>{SOLID_LINE}<br>{SOLID_LINE}"

        lines.extend([
            "",
            f"| {t('box_bullets_table_header', lang=lang)} |",
            "| :--- |",
            f"| {box_prompt} |",
            "",
        ])
        for idx, sh in enumerate(subs, start=1):
            lines.append(f"- **{t('box_bullets_evidence_label', lang=lang, idx=idx, name=sh['name'])}**\n{DOTTED_LINE}\n{DOTTED_LINE}")
            keys.append(f"Bullet {idx} Evidence ({sh['name']}): {sh['gist']} {sh['citation']}")
        keys.insert(0, f"Box & Bullets Central Idea Exemplar: {kb['exemplar_central_idea']}")

    elif ci_code == "ci_04_cer_paragraph":
        lines.append(f"{dir_prefix} {t('cer_directions', lang=lang, pages=pp)}")
        if is_scaffolded:
            c_tag = "AFIRMACIÓN (Idea central):" if is_es else "CLAIM (Central Idea):"
            lines.append(f"- **{c_tag}** *{kb['scaffolded_central_idea_stem']}*")
            lines.append(f"- **{t('cer_evidence_label', lang=lang, pages=pp)}** *{t('cer_evidence_starter', lang=lang, page=section_meta['start_page'])}* _________________________________________________________")
            lines.append(f"- **{t('cer_reasoning_label', lang=lang)}** *{t('cer_reasoning_starter', lang=lang)}* _________________________________________________________")
        else:
            lines.append(f"- **{t('cer_claim_label', lang=lang)}**\n{SOLID_LINE}")
            lines.append(f"- **{t('cer_evidence_label', lang=lang, pages=pp)}**\n{SOLID_LINE}\n{SOLID_LINE}")
            lines.append(f"- **{t('cer_reasoning_label', lang=lang)}**\n{SOLID_LINE}\n{SOLID_LINE}")
        keys.append(f"CER Claim Exemplar: {kb['exemplar_central_idea']}")
        keys.append(f"CER Evidence & Reasoning: {subs[0]['gist']} {subs[0]['citation']}; {subs[-1]['gist']} {subs[-1]['citation']}")

    else:  # ci_03_what_so_what or Anti-Copycat synthesis modes
        if pmi_code == "pmi_01_prove_it":
            pmi1_hdr = "**Instrucciones (Demostrar la idea):**" if is_es else "**Directions (Prove It!):**"
            lines.append(f"{pmi1_hdr} {t('prove_it_directions', lang=lang)}")
            for idx, sh in enumerate(subs, start=1):
                lines.append(f"- **{t('prove_it_label', lang=lang, idx=idx, name=sh['name'])}**\n{DOTTED_LINE}\n{DOTTED_LINE}")
                keys.append(f"Proof {idx} ({sh['name']}): {sh['gist']} {sh['citation']}")
        elif pmi_code == "pmi_02_subheading_focus":
            pmi2_dir = (
                "**Instrucciones (Enfoque por subtítulo):** El libro de texto imprimió solo una oración básica para toda la sección. Expresa la idea central de cada subtítulo en tus propias palabras y luego combínalas:"
                if is_es else
                "**Directions (Subheading Focus):** The textbook printed only 1 basic sentence for the whole section. State the central idea of each subheading in your own words, then combine them:"
            )
            lines.append(pmi2_dir)
            for idx, sh in enumerate(subs, start=1):
                c_lbl = f"Idea central para {sh['name']}:" if is_es else f"Central Idea for {sh['name']}:"
                lines.append(f"- **{c_lbl}**\n{SOLID_LINE}\n{SOLID_LINE}")
                keys.append(f"Subheading {idx} Central Idea ({sh['name']}): {sh['gist']} {sh['citation']}")
            con_lbl = "**Conexión de toda la sección:**" if is_es else "**Whole-Section Connection:**"
            lines.append(con_lbl)
            lines.append(SOLID_LINE)
            lines.append(SOLID_LINE)
        elif pmi_code == "pmi_03_upgrade_it":
            pmi3_dir = (
                f"**Instrucciones (Ampliar la afirmación histórica):** Amplía la oración básica del libro de texto anterior convirtiéndola en una afirmación histórica detallada de 8.º grado que nombre las leyes específicas, los personajes históricos y las consecuencias de las páginas {pp}:"
                if is_es else
                f"**Directions (Upgrade the Claim):** Upgrade the textbook's basic 5th-grade sentence above into a detailed 8th-grade historical claim that names the specific laws, historical figures, and consequences from pages {pp}:"
            )
            lines.append(pmi3_dir)
            if is_scaffolded:
                if kb.get("word_bank"):
                    wb_lbl = "Términos clave a incluir:" if is_es else "Key Terms to Include:"
                    lines.append(f"*{wb_lbl}* **{', '.join(kb['word_bank'][:4])}**")
                lines.append(f"*{kb['scaffolded_central_idea_stem']}*")
            else:
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
        else:
            wsw_hdr = (
                "**Instrucciones ('¿Qué ocurrió? + ¿Qué importancia tuvo?'):**"
                if is_es else
                "**Directions ('What Happened? + So What?'):**"
            )
            lines.append(f"{wsw_hdr} {t('what_so_what_directions', lang=lang, code=section_meta['section_code'])}")
            if is_scaffolded:
                if kb.get("word_bank"):
                    wb_lbl = "Términos clave a incluir:" if is_es else "Key Terms to Include:"
                    lines.append(f"*{wb_lbl}* **{', '.join(kb['word_bank'][:4])}**")
                lines.append(f"*{kb['scaffolded_central_idea_stem']}*")
            else:
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
                lines.append(SOLID_LINE)
        keys.append(f"Central Idea ('What + So What' / Upgraded Main Idea): {kb['exemplar_central_idea']}")

    return "\n".join(lines), keys


CHAPTER_5_TWR_STEMS: Dict[str, str] = {
    "1.1": "Tensions grew between Britain and the colonies",
    "1.2": "Parliament passed new tax laws to raise revenue from the colonies",
    "1.3": "Colonists united to protest and boycott British goods",
    "1.4": "Benjamin Franklin urged Parliament to repeal colonial taxes",
    "2.1": "Colonists organized widespread boycotts against the Townshend Acts",
    "2.2": "Tensions in Boston escalated between colonists and British soldiers",
    "2.3": "Parliament passed the Coercive Acts to punish Massachusetts",
    "2.4": "Colonists used everyday objects and political symbols to resist British control",
    "3.1": "Colonial delegates gathered at the First Continental Congress",
    "3.2": "Patriot messengers rode through the night to alert colonial militias",
    "3.3": "Colonial Minutemen clashed with British troops at Lexington and Concord",
    "3.4": "Colonial militia defended the North Bridge at Concord against British regulars",
    "4.1": "Patriot forces fought fiercely against British troops at Bunker Hill",
    "4.2": "Colonial troops fortified strategic hills overlooking Boston Harbor",
    "4.3": "Thomas Paine urged American colonists to declare full independence",
    "4.4": "The Continental Congress adopted the Declaration of Independence",
    "4.5": "Diverse Americans demanded liberty and equal rights during the Revolution",
}

CHAPTER_5_TWR_STEMS_ES: Dict[str, str] = {
    "1.1": "Aumentaron las tensiones entre Gran Bretaña y las colonias",
    "1.2": "El Parlamento aprobó nuevas leyes impositivas para recaudar ingresos de las colonias",
    "1.3": "Los colonos se unieron para protestar y boicotear las mercancías británicas",
    "1.4": "Benjamin Franklin instó al Parlamento a derogar los impuestos coloniales",
    "2.1": "Los colonos organizaron boicots generalizados contra las Leyes Townshend",
    "2.2": "Las tensiones en Boston aumentaron entre los colonos y los soldados británicos",
    "2.3": "El Parlamento aprobó las Leyes Coercitivas para castigar a Massachusetts",
    "2.4": "Los colonos usaron objetos cotidianos y símbolos políticos para resistir el control británico",
    "3.1": "Los delegados coloniales se reunieron en el Primer Congreso Continental",
    "3.2": "Los mensajeros patriotas cabalgaron durante la noche para alertar a las milicias coloniales",
    "3.3": "Los Minutemen coloniales se enfrentaron con las tropas británicas en Lexington y Concord",
    "3.4": "La milicia colonial defendió el puente North Bridge en Concord contra los soldados regulares británicos",
    "4.1": "Las fuerzas patriotas lucharon con valentía contra las tropas británicas en Bunker Hill",
    "4.2": "Las tropas coloniales fortificaron colinas estratégicas que dominaban el puerto de Boston",
    "4.3": "Thomas Paine instó a los colonos norteamericanos a declarar su total independencia",
    "4.4": "El Congreso Continental aprobó la Declaración de Independencia",
    "4.5": "Diversos sectores de la población norteamericana exigieron libertad e igualdad durante la Revolución",
}


def _get_twr_because_but_so_stem(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    lang: str = "en",
) -> str:
    """
    Returns an authentic, capitalized historical stem for TWR 'Because, But, So' sentence expansion.
    Enforces design rule: Question stems must NEVER include 'In Section X.X' or '(Section Title)'.
    Section metadata belongs exclusively in the top header badge.
    """
    sec_code = str(section_meta.get("section_code", "")).strip()
    ch_num = section_meta.get("chapter_num", 0)

    if lang == "es":
        if ch_num == 5 and sec_code in CHAPTER_5_TWR_STEMS_ES:
            return CHAPTER_5_TWR_STEMS_ES[sec_code]

        raw = _normalize_inline_text(
            kb.get("printed_main_idea")
            or section_meta.get("printed_main_idea")
            or (kb.get("subheadings", [{}])[0].get("gist") if kb.get("subheadings") else "")
            or "Los acontecimientos históricos marcaron el desarrollo de la nación"
        )

        cleaned = re.sub(r"^(?:En\s+la\s+secci[óo]n|En\s+secci[óo]n)\s+[^\s,()]+(?:\s*\([^)]*\))?,?\s*", "", raw, flags=re.IGNORECASE)
        sec_title = section_meta.get("title", "")
        if sec_title:
            cleaned = re.sub(r"\(" + re.escape(sec_title) + r"\),?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = cleaned.strip().rstrip(".,;:")
        return (cleaned[0].upper() + cleaned[1:]) if cleaned else "Los acontecimientos históricos marcaron el desarrollo de la nación"

    # English default
    if ch_num == 5 and sec_code in CHAPTER_5_TWR_STEMS:
        return CHAPTER_5_TWR_STEMS[sec_code]

    raw = _normalize_inline_text(
        kb.get("printed_main_idea")
        or section_meta.get("printed_main_idea")
        or (kb.get("subheadings", [{}])[0].get("gist") if kb.get("subheadings") else "")
        or "Historical developments shaped the growth of the nation"
    )

    # Strip any 'In Section ...' prefix
    cleaned = re.sub(r"^In\s+Section\s+[^\s,()]+(?:\s*\([^)]*\))?,?\s*", "", raw, flags=re.IGNORECASE)

    # Strip any parenthetical section title if present
    sec_title = section_meta.get("title", "")
    if sec_title:
        cleaned = re.sub(r"\(" + re.escape(sec_title) + r"\),?\s*", "", cleaned, flags=re.IGNORECASE)

    # Strip trailing punctuation
    cleaned = cleaned.strip().rstrip(".,;:")

    # Ensure capitalized start
    if cleaned:
        cleaned = cleaned[0].upper() + cleaned[1:]
    else:
        cleaned = "Historical developments shaped the growth of the nation"

    return cleaned


def _get_twr_subordinating_clause(gist: str, max_words: int = 14) -> str:
    """
    Extracts a clean, grammatically coherent dependent clause from a subheading gist for TWR subordinating conjunctions.
    Never slices mid-word, strips duplicate leading conjunctions, trims dangling trailing prepositions, and strips bracket citations.
    """
    if not gist:
        return "los acontecimientos históricos marcaron esta era"
    # Clean newlines, brackets, and spacing around punctuation
    text = _normalize_inline_text(re.sub(r"\[.*?\]", "", gist))
    text = text.rstrip(".!?;:,")

    # Strip any leading subordinating conjunction to prevent double-conjunction stems (e.g. "When even though...")
    text = re.sub(
        r"^(?:even\s+though|although|though|while|when|because|since|after|before|"
        r"aunque|cuando|mientras|porque|despu[ée]s\s+de\s+que|antes\s+de\s+que|a\s+pesar\s+de\s+que)\s+",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()

    words = text.split()
    if len(words) <= max_words:
        clause = text
    else:
        # Search for a natural clause boundary (comma, semicolon) between word 5 and max_words + 4
        comma_indices = [i for i, w in enumerate(words[:max_words + 4]) if w.endswith(",") or w.endswith(";")]
        valid_commas = [i for i in comma_indices if i >= 4]
        if valid_commas:
            split_idx = valid_commas[-1] + 1
            clause = " ".join(words[:split_idx]).rstrip(",;")
        else:
            # Cut cleanly at a word boundary
            clause = " ".join(words[:max_words])

    # Trim dangling trailing prepositions, articles, or conjunctions
    dangling_stops = {
        "of", "the", "a", "an", "to", "in", "on", "for", "with", "by", "from", "and", "or", "at", "into",
        "de", "del", "el", "la", "los", "las", "un", "una", "en", "a", "con", "por", "para", "y", "o", "al",
    }
    c_words = clause.split()
    while len(c_words) > 4 and c_words[-1].rstrip(",;:-–").lower() in dangling_stops:
        c_words.pop()
    clause = " ".join(c_words).strip().rstrip(",;:-–")

    if clause:
        # Preserve proper-noun capitalization if second character is not lowercase or if known proper starter
        first_w = clause.split()[0]
        if first_w.lower() not in {"king", "queen", "parliament", "congress", "britain", "great", "american", "america", "george", "thomas", "benjamin", "patrick", "john", "paul", "samuel", "pontiac", "france", "spain", "new", "massachusetts", "virginia", "boston", "philadelphia", "gran", "estados", "américa", "nueva", "francia", "españa"}:
            clause = clause[0].lower() + clause[1:]
    return clause


def _render_builtin_questions_and_optional_twr(
    section_meta: Dict[str, Any],
    kb: Dict[str, Any],
    blueprint: Dict[str, Any],
    rec_info: Dict[str, Any],
    is_scaffolded: bool,
    lang: str = "en",
) -> Tuple[str, List[str]]:
    """Renders any toggled-on Textbook Historical Thinking / Critical Viewing questions or Optional TWR."""
    is_es = (lang == "es")
    ht = section_meta.get("historical_thinking", {})
    cv = section_meta.get("critical_viewing", [])
    blocks = []
    keys = []
    pp = section_meta['printed_pages']

    if blueprint.get("include_reading_check_q1") and ht.get("q1_reading_check"):
        q1 = ht["q1_reading_check"]
        pg_lbl = f"pág. {section_meta['end_page']}" if is_es else f"p. {section_meta['end_page']}"
        q1_title = f"**Verificación de lectura del libro ({pg_lbl}):** *{q1}*" if is_es else f"**Textbook Reading Check ({pg_lbl}):** *{q1}*"
        blocks.append(q1_title)
        if is_scaffolded:
            s_tag = "*Inicio de oración:" if is_es else "*Sentence Starter:"
            starter = _clean_word_truncate(kb['reading_check_a'], 42)
            blocks.append(f"{s_tag} {starter}* _________________________________________________________")
        else:
            blocks.append(SOLID_LINE)
        keys.append(f"Textbook #1 Reading Check ({pg_lbl}): {kb['reading_check_a']}")

    if blueprint.get("include_skill_q2") and ht.get("q2_skill"):
        q2 = ht["q2_skill"]
        pg_lbl = f"pág. {section_meta['end_page']}" if is_es else f"p. {section_meta['end_page']}"
        q2_title = f"**Habilidad de razonamiento histórico ({pg_lbl}):** *{q2}*" if is_es else f"**Historical Thinking Skill ({pg_lbl}):** *{q2}*"
        blocks.append(q2_title)
        blocks.append(SOLID_LINE)
        keys.append(f"Textbook #2 Skill Question ({pg_lbl}): {kb['skill_q2_a']}")

    if rec_info.get("include_critical_viewing") and cv:
        cv_title = f"**Observación crítica — Análisis de mapas y recursos visuales:** *{cv[0]}*" if is_es else f"**Critical Viewing — Map & Visual Analysis:** *{cv[0]}*"
        blocks.append(cv_title)
        blocks.append(SOLID_LINE)
        keys.append(f"Critical Viewing Analysis: {kb['critical_viewing_a']}")

    twr_code = blueprint.get("optional_twr_strategy", "twr_none")
    if twr_code and twr_code != "twr_none":
        stem_base = _get_twr_because_but_so_stem(section_meta, kb, lang=lang)
        if twr_code == "twr_because_but_so":
            ext_label = "Extensión de escritura (Porque, Pero, Por lo tanto):" if is_es else "Writing Extension (Because, But, So):"
            blocks.extend([
                f"**{ext_label}** {t('twr_bbs_directions', lang=lang)}",
                f"1. {stem_base} **{t('twr_bbs_because', lang=lang)}**\n{SOLID_LINE}\n{SOLID_LINE}",
                f"2. {stem_base}, **{t('twr_bbs_but', lang=lang)}**\n{SOLID_LINE}\n{SOLID_LINE}",
                f"3. {stem_base}, **{t('twr_bbs_so', lang=lang)}**\n{SOLID_LINE}\n{SOLID_LINE}",
            ])
            keys.extend([
                f"TWR Because Stem: {stem_base} {t('twr_bbs_because', lang=lang)} ... (verify causal historical evidence from pp. {pp})",
                f"TWR But Stem: {stem_base}, {t('twr_bbs_but', lang=lang)} ... (verify contrasting historical evidence from pp. {pp})",
                f"TWR So Stem: {stem_base}, {t('twr_bbs_so', lang=lang)} ... (verify consequent historical evidence from pp. {pp})",
            ])
        elif twr_code == "twr_subordinating":
            ext_label = "Extensión de escritura (Conjunciones subordinantes):" if is_es else "Writing Extension (Subordinating Conjunctions):"
            c1_tag = "Aunque" if is_es else "Although"
            c2_tag = "Cuando" if is_es else "When"
            sh1_gist = kb["subheadings"][0]["gist"] if kb.get("subheadings") else ""
            sh2_gist = kb["subheadings"][-1]["gist"] if kb.get("subheadings") else ""
            stem1 = _get_twr_subordinating_clause(sh1_gist)
            stem2 = _get_twr_subordinating_clause(sh2_gist)
            blocks.extend([
                f"**{ext_label}** {t('twr_subordinating_directions', lang=lang, pages=pp)}",
                f"1. **{c1_tag}** {stem1},\n{SOLID_LINE}\n{SOLID_LINE}",
                f"2. **{c2_tag}** {stem2},\n{SOLID_LINE}\n{SOLID_LINE}",
            ])
            keys.append(f"Writing Extension (Subordinating Conjunctions): {kb['exemplar_central_idea']}")
        elif twr_code == "twr_kernel_expansion":
            k_subj = (
                "Los colonos se opusieron a las políticas imperiales británicas."
                if is_es else
                "Colonists resisted British imperial policies."
            )
            ext_label = "Extensión de escritura (Expansión de oraciones):" if is_es else "Writing Extension (Sentence Expansion):"
            blocks.extend([
                f"**{ext_label}** {t('twr_kernel_directions', lang=lang, pages=pp)}",
                f"**{t('twr_kernel_label', lang=lang)}** *{k_subj}*",
                f"- **{'¿Cuándo?' if is_es else 'When?'}** {DOTTED_LINE}",
                f"- **{'¿Dónde?' if is_es else 'Where?'}** {DOTTED_LINE}",
                f"- **{'¿Por qué?' if is_es else 'Why?'}** {DOTTED_LINE}",
                f"**{t('twr_kernel_expanded_label', lang=lang)}**",
                SOLID_LINE,
                SOLID_LINE,
            ])
            keys.append(f"Writing Extension (Sentence Expansion): {kb['exemplar_central_idea']}")
        elif twr_code == "twr_appositives":
            v_words = [v.get("word") for v in section_meta.get("official_vocab", []) if v.get("word")]
            def _cap_first(s: str) -> str:
                s = s.strip()
                return (s[0].upper() + s[1:]) if s else s
            if is_es:
                app_subj1 = _cap_first(v_words[0]) if v_words else "El rey Jorge III"
                app_subj2 = _cap_first(v_words[1]) if len(v_words) > 1 else "Los colonos norteamericanos"
                ext_label = "Extensión de escritura (Aposiciones):"
                blocks.extend([
                    f"**{ext_label}** {t('twr_appositives_directions', lang=lang)}",
                    f"1. **{app_subj1}**, ____________________________________________, influyó en los acontecimientos de las colonias.",
                    f"2. **{app_subj2}**, ____________________________________________, marcó la resistencia colonial durante esta época.",
                ])
            else:
                app_subj1 = _cap_first(v_words[0]) if v_words else "King George III"
                app_subj2 = _cap_first(v_words[1]) if len(v_words) > 1 else "The American colonists"
                ext_label = "Writing Extension (Appositive Phrases):"
                blocks.extend([
                    f"**{ext_label}** {t('twr_appositives_directions', lang=lang)}",
                    f"1. **{app_subj1}**, ____________________________________________, influenced events across the colonies.",
                    f"2. **{app_subj2}**, ____________________________________________, shaped colonial resistance during this era.",
                ])
            keys.append(f"Writing Extension (Appositives): {kb['exemplar_central_idea']}")

    return "\n\n".join(blocks), keys

    return "\n\n".join(blocks), keys


def _format_grade_box_token(grade_box_mode: str, label_prefix: str = "Section Check") -> str:
    if grade_box_mode == "none":
        return ""
    if grade_box_mode == "points_10":
        return f"[GRADE_BOX: {label_prefix}   _____/10]"
    # Standard clean score notation across the board
    return f"[GRADE_BOX: {label_prefix}   _____/100]"


# ─────────────────────────────────────────────────────────────────────────────
# MAIN SECTION PACKET GENERATOR (1-PAGE OR 2-PAGE, STANDARD & SCAFFOLDED)
# ─────────────────────────────────────────────────────────────────────────────

def generate_section_packet(
    section_meta: Dict[str, Any],
    blueprint: Dict[str, Any],
    markdown_text: str = ""
) -> Dict[str, Any]:
    """
    Generates the complete Student Section Packet (both Standard and Scaffolded editions)
    and the Section Teacher Plan & Clipboard Answer Key (with exact [p. X, "SUBHEADING", ¶Y] citations)
    strictly following the teacher's custom Blueprint.
    """
    if not markdown_text and section_meta.get("md_file"):
        md_p = Path(section_meta["md_file"])
        if md_p.exists():
            markdown_text = md_p.read_text(encoding="utf-8")

    kb = build_dynamic_section_knowledge(section_meta, markdown_text)
    rec = recommend_section_strategies(section_meta, markdown_text, blueprint)

    ch_num = section_meta["chapter_num"]
    sec_code = str(section_meta["section_code"])
    sec_title = section_meta["title"]
    pp = section_meta["printed_pages"]
    pages_per_sec = int(blueprint.get("pages_per_section", 1))
    vocab_mode = blueprint.get("vocab_mode", "vocab_official_box")
    reading_mode = blueprint.get("reading_mode", "mode_mixed_flexible")
    grade_box_mode = blueprint.get("grade_box_mode", "stamp_box")

    def _assemble_edition(is_scaf: bool) -> Tuple[str, List[str], Dict[str, Any]]:
        ed_tag = " *(Scaffolded Support Edition)*" if is_scaf else ""
        header_line = f"## Section {sec_code}: {sec_title} (Textbook pp. {pp}){ed_tag}"

        v_md, v_keys = _render_vocab_component(section_meta, kb, vocab_mode, is_scaf)
        custom_pfx = blueprint.get("custom_reading_mode_text", "")
        r_md, r_keys = _render_reading_organizer_component(
            section_meta, kb, rec["reading_organizer_code"], reading_mode, is_scaf, custom_prefix=custom_pfx
        )
        c_md, c_keys = _render_central_idea_and_anti_copycat_component(
            section_meta, kb, rec["central_idea_code"], rec["printed_main_idea_mode_code"], is_scaf
        )
        q_md, q_keys = _render_builtin_questions_and_optional_twr(
            section_meta, kb, blueprint, rec, is_scaf
        )

        all_keys = v_keys + r_keys + c_keys + q_keys

        if pages_per_sec == 1:
            # 1-Page Compact Mode: Fit cleanly onto a single page
            blocks = [header_line]
            if v_md:
                blocks.append(v_md)
            blocks.append(r_md)
            blocks.append(c_md)
            if q_md:
                blocks.append(q_md)
            gb = _format_grade_box_token(grade_box_mode, f"Sec {sec_code}")
            if gb:
                blocks.append(gb)
            raw_md = "\n\n".join(b for b in blocks if b.strip())
            fitted_md, budget_info = enforce_page_budget_guardrail(sanitize_aesthetics(raw_md), target_pages=1)
            return fitted_md, all_keys, budget_info
        else:
            # 2-Page Front-and-Back Mode: Page 1 = Vocab + Active Reading Organizer; Page 2 = Central Idea + Built-In Questions
            p1_blocks = [f"{header_line} — Part 1: Active Reading"]
            if v_md:
                p1_blocks.append(v_md)
            p1_blocks.append(r_md)
            gb1 = _format_grade_box_token(grade_box_mode, f"Sec {sec_code} (Pt 1)")
            if gb1:
                p1_blocks.append(gb1)

            p2_blocks = [f"## Section {sec_code}: {sec_title} (pp. {pp}) — Part 2: Central Idea & Synthesis"]
            p2_blocks.append(c_md)
            if q_md:
                p2_blocks.append(q_md)
            gb2 = _format_grade_box_token(grade_box_mode, f"Sec {sec_code} (Pt 2)")
            if gb2:
                p2_blocks.append(gb2)

            p1_str, b1 = enforce_page_budget_guardrail(sanitize_aesthetics("\n\n".join(p1_blocks)), target_pages=1)
            p2_str, b2 = enforce_page_budget_guardrail(sanitize_aesthetics("\n\n".join(p2_blocks)), target_pages=1)
            combined_md = f"{p1_str}\n\n[PAGE_BREAK]\n\n{p2_str}"
            return combined_md, all_keys, {
                "target_pages": 2,
                "final_layout_units": round(b1["final_layout_units"] + b2["final_layout_units"], 1),
                "max_budget_units": 56,
                "was_auto_compacted": b1["was_auto_compacted"] or b2["was_auto_compacted"],
                "fits_cleanly": b1["fits_cleanly"] and b2["fits_cleanly"],
            }

    std_md, key_items, std_budget = _assemble_edition(is_scaf=False)
    scaf_md, _, scaf_budget = _assemble_edition(is_scaf=True)

    # Build Section Teacher Plan & Clipboard Answer Key
    rm_obj = get_strategy_by_code(READING_MODES, reading_mode)
    teacher_lines = [
        f"# Teacher Plan & Clipboard Key: Chp {ch_num:02d}, Sec. {sec_code} — {sec_title}",
        f"**Textbook Pages:** {pp}  |  **Class Period:** 40 Minutes ({pages_per_sec} Page{'s' if pages_per_sec > 1 else ''} in Packet)  |  **Reading Mode:** {rm_obj['short_name']}",
        "",
        "### Suggested 40-Minute Pacing & Facilitation Guide",
        "| Time | Classroom Routine | Facilitation & Grounding Focus |",
        "| :--- | :--- | :--- |",
        f"| **0–5 min** | **Preview & Official Vocab** | Preview section subheadings on pp. {pp} and key terms (*{', '.join(kb.get('word_bank', [])[:4])}*). |",
        f"| **5–25 min** | **Chunked Reading & Organizer** | **{rec['reading_organizer_short']}** ({rm_obj['short_name']}). Pause after each subheading so students complete the organizer using text evidence. |",
        f"| **25–35 min** | **Central Idea Synthesis** | **{rec['central_idea_short']}** + *{rec['printed_main_idea_mode_short']}*. Ensure students cite details rather than copying the p. {section_meta['start_page']} Main Idea box verbatim. |",
        f"| **35–40 min** | **Check & Stamp / Tracker** | Circulate with the Clipboard Key below; students log their 1-sentence Central Idea on the Chapter Cover Study Guide Tracker. |",
        "",
        "---",
        f"## Clipboard Answer Key & Exact Paragraph Locators (Section {sec_code}: pp. {pp})",
        f"- **Textbook Printed Main Idea (p. {section_meta['start_page']}):** *\"{kb['printed_main_idea']}\"*",
        f"- **Exemplar Whole-Section Central Idea:** **{kb['exemplar_central_idea']}**",
        f"- **Scaffolded Stem Key:** *{kb['scaffolded_central_idea_stem']}*",
        "",
        "### Item-by-Item Key & Textbook Paragraph Citations",
    ]
    for k_item in key_items:
        teacher_lines.append(f"- {k_item}")

    teacher_md = sanitize_aesthetics("\n".join(teacher_lines))

    return {
        "section_id": section_meta["id"],
        "chapter_num": ch_num,
        "chapter_title": section_meta["chapter_title"],
        "section_code": sec_code,
        "section_title": sec_title,
        "printed_pages": pp,
        "pages_per_section": pages_per_sec,
        "recommendations": rec,
        "page_budget": std_budget,
        "student_standard_md": std_md,
        "student_scaffolded_md": scaf_md,
        "teacher_key_md": teacher_md,
        "clipboard_entry": {
            "section_code": sec_code,
            "section_title": sec_title,
            "printed_pages": pp,
            "reading_organizer_short": rec["reading_organizer_short"],
            "central_idea_short": rec["central_idea_short"],
            "anti_copycat_short": rec["printed_main_idea_mode_short"],
            "printed_main_idea": kb["printed_main_idea"],
            "exemplar_central_idea": kb["exemplar_central_idea"],
            "key_items": key_items,
            "vocab_words": [v["word"] for v in section_meta.get("official_vocab", [])[:4]],
        },
    }


CANONICAL_VOCAB_DEFINITIONS: Dict[str, str] = {
    "kayak": "a small, narrow Inuit boat propelled by a double-bladed paddle, covered with watertight sealskin",
    "vassal": "a person granted the use of land by a feudal lord in exchange for homage, fealty, and military service",
    "oasis": "a fertile, isolated area in an arid desert where freshwater allows vegetation and human settlement",
    "trans-Siberian": "trade routes traversing the Sahara Desert between West Africa and the Mediterranean world",
    "mission": "a Spanish religious settlement established by Catholic priests to convert indigenous peoples to Christianity",
    "Fundamental Orders of Connecticut": "an early colonial charter and written constitution adopted in 1639 establishing representative government in Connecticut",
    "provisions": "supplies of food, water, and other necessary goods needed for a voyage or military campaign",
    "backcountry": "the rural, sparsely populated frontier region inland from the Atlantic coastal plains",
    "salutary neglect": "an unofficial British policy of loosely enforcing trade regulations in the American colonies as long as they remained economically profitable",
    "Proclamation of 1763": "a British law forbidding American colonists from settling west of the Appalachian Mountains",
    "minutemen": "companies of handpicked, specially trained colonial militia members ready to fight at a minute's notice",
    "earthwork": "a temporary fortification constructed from earth and soil to provide cover for soldiers in battle",
    "Hessian": "German soldier hired by the British to fight against the American colonists in the Revolutionary War",
    "Declaration of Independence": "the 1776 document written primarily by Thomas Jefferson declaring the American colonies free and independent from Great Britain",
    "unalienable right": "a basic human right that cannot be taken away by any government",
    "pacifist": "a person who stands against war, combat, and violence",
    "Treaty of Paris of 1783": "the peace agreement signed by Britain and the United States officially ending the Revolutionary War and recognizing American independence",
    "sovereign": "possessing supreme, independent political authority; self-governing",
    "Northwest Ordinance of 1787": "a law passed by Congress establishing a framework for governing the Northwest Territory and admitting new states on equal footing",
    "Ordinance of 1785": "a law that set up a standardized system for surveying, subdividing, and selling public land in the Northwest Territory",
    "Cabinet": "an advisory body made up of the heads of the executive departments who advise the president",
    "inauguration": "an official ceremony marking the formal beginning of a president's term of office",
    "national debt": "the total amount of money owed by a nation's government to its creditors and lenders",
    "tariff": "a tax or customs duty placed on imported goods coming into a country",
    "XYZ Affair": "a 1797 incident in which French agents demanded bribes from American diplomats, creating hostility between the nations",
    "Judiciary Act of 1801": "a federal law passed by Federalists to reorganize the federal court system and appoint midnight judges before Thomas Jefferson took office",
    "yellow fever": "an infectious, often-fatal tropical disease transmitted by mosquitoes that devastated French troops in Haiti",
    "Embargo Act of 1807": "a federal law prohibiting American merchant ships from trading in all foreign ports, designed to force Britain and France to respect U.S. neutrality",
    "War Hawks": "members of Congress, primarily from the South and West, who strongly pressured President Madison to declare war against Britain",
    "War of 1812": "a conflict between the United States and Great Britain caused by trade restrictions, impressment of American sailors, and British support for Native American resistance",
    "factory system": "a method of industrial manufacturing in which large crews of workers operate power-driven machinery in one central facility",
    "cotton gin": "a machine invented by Eli Whitney that quickly separated cotton fibers from their seeds, vastly increasing raw cotton output",
    "Expansion and Growth abolition": "the formal movement and legal effort to put an end to the practice of slavery",
    "abolition": "the formal movement and legal effort to put an end to the practice of slavery",
}


def _get_clean_vocab_definition(item: Dict[str, Any]) -> str:
    """Returns a valid, textbook-grounded definition, resolving empty strings or placeholder text."""
    word = str(item.get("word", "")).strip()
    d = (item.get("definition") or "").strip()
    if not d or d.lower().startswith("defined in context") or "key historical concept" in d.lower():
        if word in CANONICAL_VOCAB_DEFINITIONS:
            return CANONICAL_VOCAB_DEFINITIONS[word]
        clean_w = word.replace("Expansion and Growth ", "")
        if clean_w in CANONICAL_VOCAB_DEFINITIONS:
            return CANONICAL_VOCAB_DEFINITIONS[clean_w]
    return d


def build_standalone_strategy_handout(
    section_meta: Dict[str, Any],
    strategy_category: str,
    strategy_code: str,
    markdown_text: str = "",
    is_scaffolded: bool = False,
    lang: str = "en",
    selected_paragraphs: Optional[List[int]] = None,
    cloze_density: str = "standard",
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Builds a focused, single-strategy standalone student worksheet and authentic student exemplar
    strictly grounded in the selected section spread, free from surrounding packet clutter.
    Categories: 'central_idea', 'reading_organizer', 'anti_copycat', 'twr', 'vocab', 'assessment'.
    Supports both English ('en') and authentic academic Spanish ('es').
    """
    is_es = (lang == "es")
    if is_es:
        section_meta = get_localized_section_meta(section_meta, lang="es")

    if not markdown_text and section_meta.get("md_file"):
        md_p = Path(section_meta["md_file"])
        if md_p.exists():
            markdown_text = md_p.read_text(encoding="utf-8")
    elif is_es and section_meta.get("md_file"):
        # Ensure Spanish markdown is used when lang=='es'
        md_p = Path(section_meta["md_file"])
        if md_p.exists():
            markdown_text = md_p.read_text(encoding="utf-8")

    kb = build_dynamic_section_knowledge(section_meta, markdown_text, lang=lang)
    ch_num = section_meta["chapter_num"]
    sec_code = str(section_meta["section_code"])
    sec_title = section_meta["title"]
    pp = section_meta["printed_pages"]

    # Normalize category based on strategy code prefix to guarantee robust routing
    if strategy_code.startswith("crit_"):
        strategy_category = "critical_thinking"
    elif strategy_code.startswith("ci_"):
        strategy_category = "central_idea"
    elif strategy_code.startswith("read_") or strategy_code.startswith("ro_"):
        strategy_category = "reading_organizer"
    elif strategy_code.startswith("pmi_") or strategy_code.startswith("mode_"):
        strategy_category = "anti_copycat"
    elif strategy_code.startswith("twr_"):
        strategy_category = "twr"

    if strategy_code == "read_06_whole_section_cloze":
        s_obj = get_strategy_by_code(READING_ORGANIZERS, strategy_code)
        std_code = "CCSS RH.6-8.1 / RH.6-8.2"
        cloze_data = build_whole_section_cloze_content(
            section_meta,
            kb,
            markdown_text=markdown_text,
            lang=lang,
            selected_paragraphs=selected_paragraphs,
            cloze_density=cloze_density,
        )
        keys = list(cloze_data["keys"])
        comp_qs = cloze_data.get("comp_qs") or get_section_comprehension_questions(section_meta, kb, lang=lang, selected_paragraphs=selected_paragraphs)
        q1 = comp_qs["q1"]
        q2 = comp_qs["q2"]
        is_single_page = cloze_data.get("is_single_page", False)
        is_intensive = (cloze_density.lower() == "intensive")

        if is_intensive:
            clean_strat_focus = "Whole-Section CLOZE Reading (Intensive — 40 Blanks)"
            localized_strat_focus = "Lectura CLOZE de toda la sección (Intensiva — 40 espacios)" if is_es else clean_strat_focus
        else:
            clean_strat_focus = "Whole-Section CLOZE Reading (Standard — 20 Blanks)"
            localized_strat_focus = "Lectura CLOZE de toda la sección (Estándar — 20 espacios)" if is_es else clean_strat_focus

        localized_strat_name = get_localized_strategy_name(s_obj["name"], lang=lang)

        word_bank_str = ", ".join(cloze_data["word_bank"])
        p1_dir_std = t("cloze_whole_section_directions_std", lang=lang, prefix="", pages=pp).strip()
        p1_dir_scaf = t("cloze_whole_section_directions_scaf", lang=lang, prefix="", pages=pp).strip()
        if p1_dir_std:
            p1_dir_std = p1_dir_std[0].upper() + p1_dir_std[1:]
        if p1_dir_scaf:
            p1_dir_scaf = p1_dir_scaf[0].upper() + p1_dir_scaf[1:]

        # Comprehension questions blocks for Page 2
        if is_es:
            std_q_blocks = [
                "### Preguntas de comprensión de la sección",
                "",
                f"1. **{q1['prompt']}**",
                SOLID_LINE,
                SOLID_LINE,
                "",
                f"2. **{q2['prompt']}**",
                SOLID_LINE,
                SOLID_LINE,
            ]
            scaf_q_blocks = [
                "### Preguntas de comprensión de la sección *(Edición con apoyo didáctico)*",
                "",
                f"1. **{q1['prompt']}** *{q1['hint']}*",
                f"*{q1['starter']}* ________________________________________________",
                SOLID_LINE,
                "",
                f"2. **{q2['prompt']}** *{q2['hint']}*",
                f"*{q2['starter']}* ________________________________________________",
                SOLID_LINE,
            ]
        else:
            std_q_blocks = [
                "### Section Comprehension Questions",
                "",
                f"1. **{q1['prompt']}**",
                SOLID_LINE,
                SOLID_LINE,
                "",
                f"2. **{q2['prompt']}**",
                SOLID_LINE,
                SOLID_LINE,
            ]
            scaf_q_blocks = [
                "### Section Comprehension Questions *(Scaffolded Support)*",
                "",
                f"1. **{q1['prompt']}** *{q1['hint']}*",
                f"*{q1['starter']}* ________________________________________________",
                SOLID_LINE,
                "",
                f"2. **{q2['prompt']}** *{q2['hint']}*",
                f"*{q2['starter']}* ________________________________________________",
                SOLID_LINE,
            ]

        wb_count_str = f"({len(cloze_data['word_bank'])} términos)" if is_es else f"({len(cloze_data['word_bank'])} Terms)"

        # Adaptive single-page vs 2-page spread layout
        if is_single_page:
            if is_es:
                std_blocks = [
                    f"## Sección {sec_code}: {sec_title} (págs. {pp})",
                    f"> **Enfoque de la estrategia:** {localized_strat_focus}",
                    "",
                    f"**Instrucciones:** {p1_dir_std}",
                    "",
                    cloze_data["p1_student_md"],
                    "",
                    "\n".join(std_q_blocks),
                    "",
                    f"[GRADE_BOX: Sec {sec_code}   _____/100]",
                ]
                scaf_blocks = [
                    f"## Sección {sec_code}: {sec_title} (págs. {pp}) *(Edición con apoyo didáctico)*",
                    f"> **Enfoque de la estrategia:** {localized_strat_focus}",
                    f"> **Banco de palabras {wb_count_str}:** {word_bank_str}",
                    "",
                    f"**Instrucciones:** {p1_dir_scaf}",
                    "",
                    cloze_data["p1_student_md"],
                    "",
                    "\n".join(scaf_q_blocks),
                    "",
                    f"[GRADE_BOX: Sec {sec_code}   _____/100]",
                ]
            else:
                std_blocks = [
                    f"## Section {sec_code}: {sec_title} (Textbook pp. {pp})",
                    f"> **Strategy Focus:** {clean_strat_focus}",
                    "",
                    f"**Directions:** {p1_dir_std}",
                    "",
                    cloze_data["p1_student_md"],
                    "",
                    "\n".join(std_q_blocks),
                    "",
                    f"[GRADE_BOX: Sec {sec_code}   _____/100]",
                ]
                scaf_blocks = [
                    f"## Section {sec_code}: {sec_title} (Textbook pp. {pp}) *(Scaffolded Support)*",
                    f"> **Strategy Focus:** {clean_strat_focus}",
                    f"> **Word Bank {wb_count_str}:** {word_bank_str}",
                    "",
                    f"**Directions:** {p1_dir_scaf}",
                    "",
                    cloze_data["p1_student_md"],
                    "",
                    "\n".join(scaf_q_blocks),
                    "",
                    f"[GRADE_BOX: Sec {sec_code}   _____/100]",
                ]

            fitted_std, _ = enforce_page_budget_guardrail(sanitize_aesthetics("\n\n".join(b for b in std_blocks if b.strip())), target_pages=1)
            fitted_scaf, _ = enforce_page_budget_guardrail(sanitize_aesthetics("\n\n".join(b for b in scaf_blocks if b.strip())), target_pages=1)
        else:
            # Standard Page 1 & 2 (Standard Edition has NO word bank per User Decision A3)
            p1_wb_str = ", ".join(cloze_data["p1_word_bank"])
            p2_wb_str = ", ".join(cloze_data["p2_word_bank"])
            p1_wb_count = len(cloze_data["p1_word_bank"])
            p2_wb_count = len(cloze_data["p2_word_bank"])

            if is_es:
                std_p1_blocks = [
                    f"## Sección {sec_code}: {sec_title} (págs. {pp}) — Parte 1",
                    f"> **Enfoque de la estrategia:** {localized_strat_focus}",
                    "",
                    f"**Instrucciones:** {p1_dir_std}",
                    "",
                    cloze_data["p1_student_md"],
                ]
                std_p2_blocks = [
                    f"## Sección {sec_code}: {sec_title} (págs. {pp}) — Parte 2: Continuación de la lectura",
                    "",
                    cloze_data["p2_student_md"],
                    "",
                    "\n".join(std_q_blocks),
                    "",
                    f"[GRADE_BOX: Sec {sec_code}   _____/100]",
                ]
                scaf_p1_blocks = [
                    f"## Sección {sec_code}: {sec_title} (págs. {pp}) — Parte 1 *(Edición con apoyo didáctico)*",
                    f"> **Enfoque de la estrategia:** {localized_strat_focus}",
                    f"> **Banco de palabras (Parte 1 — {p1_wb_count} términos):** {p1_wb_str}",
                    "",
                    f"**Instrucciones:** {p1_dir_scaf}",
                    "",
                    cloze_data["p1_student_md"],
                ]
                scaf_p2_blocks = [
                    f"## Sección {sec_code}: {sec_title} (págs. {pp}) — Parte 2: Continuación de la lectura *(Edición con apoyo didáctico)*",
                    f"> **Banco de palabras (Parte 2 — {p2_wb_count} términos):** {p2_wb_str}",
                    "",
                    cloze_data["p2_student_md"],
                    "",
                    "\n".join(scaf_q_blocks),
                    "",
                    f"[GRADE_BOX: Sec {sec_code}   _____/100]",
                ]
            else:
                std_p1_blocks = [
                    f"## Section {sec_code}: {sec_title} (Textbook pp. {pp}) — Part 1",
                    f"> **Strategy Focus:** {clean_strat_focus}",
                    "",
                    f"**Directions:** {p1_dir_std}",
                    "",
                    cloze_data["p1_student_md"],
                ]
                std_p2_blocks = [
                    f"## Section {sec_code}: {sec_title} (pp. {pp}) — Part 2: Reading Continuation",
                    "",
                    cloze_data["p2_student_md"],
                    "",
                    "\n".join(std_q_blocks),
                    "",
                    f"[GRADE_BOX: Sec {sec_code}   _____/100]",
                ]
                scaf_p1_blocks = [
                    f"## Section {sec_code}: {sec_title} (Textbook pp. {pp}) — Part 1 *(Scaffolded Support)*",
                    f"> **Strategy Focus:** {clean_strat_focus}",
                    f"> **Word Bank (Part 1 — {p1_wb_count} Terms):** {p1_wb_str}",
                    "",
                    f"**Directions:** {p1_dir_scaf}",
                    "",
                    cloze_data["p1_student_md"],
                ]
                scaf_p2_blocks = [
                    f"## Section {sec_code}: {sec_title} (pp. {pp}) — Part 2: Reading Continuation *(Scaffolded Support)*",
                    f"> **Word Bank (Part 2 — {p2_wb_count} Terms):** {p2_wb_str}",
                    "",
                    cloze_data["p2_student_md"],
                    "",
                    "\n".join(scaf_q_blocks),
                    "",
                    f"[GRADE_BOX: Sec {sec_code}   _____/100]",
                ]

            std_p1_fitted, _ = enforce_page_budget_guardrail(sanitize_aesthetics("\n\n".join(b for b in std_p1_blocks if b.strip())), target_pages=1)
            std_p2_fitted, _ = enforce_page_budget_guardrail(sanitize_aesthetics("\n\n".join(b for b in std_p2_blocks if b.strip())), target_pages=1)
            fitted_std = f"{std_p1_fitted}\n\n[PAGE_BREAK]\n\n{std_p2_fitted}"

            scaf_p1_fitted, _ = enforce_page_budget_guardrail(sanitize_aesthetics("\n\n".join(b for b in scaf_p1_blocks if b.strip())), target_pages=1)
            scaf_p2_fitted, _ = enforce_page_budget_guardrail(sanitize_aesthetics("\n\n".join(b for b in scaf_p2_blocks if b.strip())), target_pages=1)
            fitted_scaf = f"{scaf_p1_fitted}\n\n[PAGE_BREAK]\n\n{scaf_p2_fitted}"

        if is_es:
            exemplar_blocks = [
                f"# Modelo y clave de respuestas para el docente: Sec. {sec_code} — {localized_strat_name}",
                f"**Referencia del libro:** págs. {pp}  |  **Estándar:** {std_code}  |  **Puntuación:** 100/100",
                "",
                f"### Clave de respuestas modelo ({len(keys)} términos históricos):",
                f"> *Términos correspondientes a los espacios en blanco de la Sección {sec_code}:*",
                "",
            ]
        else:
            exemplar_blocks = [
                f"# Student Exemplar & Answer Key: Sec. {sec_code} — {s_obj['name']}",
                f"**Textbook Reference:** pp. {pp}  |  **Target Standard:** {std_code}  |  **Score:** 100/100",
                "",
                f"### Authentic 8th-Grade Student Model Response ({len(keys)} Target Blanks):",
                f"> *Complete Answer Key for Section {sec_code}:*",
                "",
            ]
        for k_item in keys:
            exemplar_blocks.append(f"- **{k_item}**")

        # Append authentic student responses for comprehension questions
        if is_es:
            exemplar_blocks.append("")
            exemplar_blocks.append("### Respuestas modelo para las preguntas de comprensión:")
            exemplar_blocks.append(f"1. **{q1['prompt']}**")
            exemplar_blocks.append(f"> **Respuesta modelo del estudiante:** {q1['exemplar']}")
            exemplar_blocks.append("")
            exemplar_blocks.append(f"2. **{q2['prompt']}**")
            exemplar_blocks.append(f"> **Respuesta modelo del estudiante:** {q2['exemplar']}")
        else:
            exemplar_blocks.append("")
            exemplar_blocks.append("### Authentic 8th-Grade Student Responses for Comprehension Questions:")
            exemplar_blocks.append(f"1. **{q1['prompt']}**")
            exemplar_blocks.append(f"> **Model Student Response:** {q1['exemplar']}")
            exemplar_blocks.append("")
            exemplar_blocks.append(f"2. **{q2['prompt']}**")
            exemplar_blocks.append(f"> **Model Student Response:** {q2['exemplar']}")

        completed_title = "### Texto completo de la sección (con respuestas en negrita):" if is_es else "### Complete Section Reading Passage (With Answer Key):"
        exemplar_blocks.append("")
        exemplar_blocks.append(completed_title)
        exemplar_blocks.append(cloze_data["p1_exemplar_md"])
        if cloze_data.get("p2_exemplar_md"):
            exemplar_blocks.append(cloze_data["p2_exemplar_md"])

        if kb.get("printed_main_idea"):
            ground_lbl = f"*Fundamentación en el libro de texto (pág. {section_meta.get('start_page', '')}):*" if is_es else f"*Textbook Source Grounding (p. {section_meta.get('start_page', '')}):*"
            exemplar_blocks.append(f"\n{ground_lbl} \"{kb['printed_main_idea']}\"")

        # Also append comprehension questions to keys list
        keys.append(f"Comprehension Q1: {q1['exemplar']}")
        keys.append(f"Comprehension Q2: {q2['exemplar']}")

        exemplar_md = "\n\n".join(exemplar_blocks)

        return {
            "student_standard_md": fitted_std,
            "student_scaffolded_md": fitted_scaf,
            "exemplar_md": exemplar_md,
            "strategy_name": localized_strat_name,
            "standard_code": std_code,
            "section_code": sec_code,
            "section_title": sec_title,
            "printed_pages": pp,
            "chapter_num": ch_num,
            "keys": keys,
            "lang": lang,
        }

    if strategy_category == "central_idea":
        s_obj = get_strategy_by_code(CENTRAL_IDEA_STRATEGIES, strategy_code)
        std_code = "CCSS RH.6-8.2"
        comp_md_std, std_keys = _render_central_idea_and_anti_copycat_component(
            section_meta, kb, strategy_code, "none", is_scaffolded=False, lang=lang
        )
        comp_md_scaf, _ = _render_central_idea_and_anti_copycat_component(
            section_meta, kb, strategy_code, "none", is_scaffolded=True, lang=lang
        )
        keys = std_keys
    elif strategy_category == "reading_organizer":
        s_obj = get_strategy_by_code(READING_ORGANIZERS, strategy_code)
        std_code = "CCSS RH.6-8.5"
        comp_md_std, std_keys = _render_reading_organizer_component(
            section_meta, kb, strategy_code, "mode_mixed_flexible", is_scaffolded=False, lang=lang
        )
        comp_md_scaf, _ = _render_reading_organizer_component(
            section_meta, kb, strategy_code, "mode_mixed_flexible", is_scaffolded=True, lang=lang
        )
        keys = std_keys
    elif strategy_category == "anti_copycat":
        s_obj = get_strategy_by_code(PRINTED_MAIN_IDEA_MODES, strategy_code)
        std_code = "CCSS RH.6-8.2"
        comp_md_std, std_keys = _render_central_idea_and_anti_copycat_component(
            section_meta, kb, "ci_03_what_so_what", strategy_code, is_scaffolded=False, lang=lang
        )
        comp_md_scaf, _ = _render_central_idea_and_anti_copycat_component(
            section_meta, kb, "ci_03_what_so_what", strategy_code, is_scaffolded=True, lang=lang
        )
        keys = std_keys
    elif strategy_category == "twr":
        if strategy_code == "twr_sentence_expansion":
            strategy_code = "twr_kernel_expansion"
        s_obj = get_strategy_by_code(OPTIONAL_TWR_STRATEGIES, strategy_code)
        std_code = "CCSS WHST.6-8.2"
        dummy_bp = {"optional_twr_strategy": strategy_code}
        comp_md_std, std_keys = _render_builtin_questions_and_optional_twr(
            section_meta, kb, dummy_bp, {}, is_scaffolded=False, lang=lang
        )
        comp_md_scaf, _ = _render_builtin_questions_and_optional_twr(
            section_meta, kb, dummy_bp, {}, is_scaffolded=True, lang=lang
        )
        keys = std_keys
    elif strategy_category in ("vocab", "vocabulary"):
        s_obj = {"name": "Vocabulary Practice", "short_name": "Vocabulary Practice", "description": "Key vocabulary application"}
        std_code = "CCSS L.6-8.4"
        vocab_items = section_meta.get("official_vocab", [])[:4]
        words_str = ", ".join(v.get("word", "") for v in vocab_items if v.get("word")) or ("términos históricos clave" if is_es else "key historical terms")

        if is_es:
            comp_md_std = (
                f"**{t('vocab_practice_title', lang='es')}**\n\n"
                f"**{t('directions_label', lang='es')}** {t('vocab_directions_std', lang='es', pages=pp)}\n\n"
            )
            for i, v in enumerate(vocab_items, 1):
                defn = v.get("definition") or "Concepto histórico clave definido en la lectura."
                comp_md_std += f"{i}. _________________________ : {defn}\n\n"

            comp_md_scaf = (
                f"**{t('vocab_practice_title', lang='es')}**\n"
                f"> **{t('word_bank_label', lang='es')}** {words_str}\n\n"
                f"**{t('directions_label', lang='es')}** {t('vocab_directions_scaf', lang='es', pages=pp)}\n\n"
            )
            for i, v in enumerate(vocab_items, 1):
                defn = v.get("definition") or "Concepto histórico clave definido en la lectura."
                comp_md_scaf += f"{i}. _________________________ : {defn}\n\n"

            keys = [f"Término de vocabulario {i} ({v.get('word', '')}): {v.get('definition', '')}" for i, v in enumerate(vocab_items, 1)]
        else:
            # Standard Edition: At-level retrieval practice (no word bank)
            comp_md_std = (
                f"**Official Section Vocabulary Practice:**\n\n"
                f"**Directions:** Read each clue below. Using the section reading on pages {pp}, write the key vocabulary term that best matches each historical definition:\n\n"
            )
            for i, v in enumerate(vocab_items, 1):
                defn = _get_clean_vocab_definition(v)
                comp_md_std += f"{i}. _________________________ : {defn}\n\n"

            # Scaffolded Edition: Supported matching with Word Bank (no first-letter giveaways)
            comp_md_scaf = (
                f"**Official Section Vocabulary Practice:**\n"
                f"> **Word Bank:** {words_str}\n\n"
                f"**Directions:** Use the **Word Bank** above to complete each clue with the correct vocabulary term from pages {pp}:\n\n"
            )
            for i, v in enumerate(vocab_items, 1):
                defn = _get_clean_vocab_definition(v)
                comp_md_scaf += f"{i}. _________________________ : {defn}\n\n"

            keys = [f"Vocabulary Term {i} ({v.get('word', '')}): {_get_clean_vocab_definition(v)}" for i, v in enumerate(vocab_items, 1)]
    elif strategy_category in ("critical_thinking", "crit"):
        s_obj = get_strategy_by_code(CRITICAL_THINKING_STRATEGIES, strategy_code)
        std_code = "CCSS RH.6-8.1 / RH.6-8.2"
        comp_md_std, std_keys = _render_critical_thinking_component(
            section_meta, kb, strategy_code, is_scaffolded=False, lang=lang
        )
        comp_md_scaf, _ = _render_critical_thinking_component(
            section_meta, kb, strategy_code, is_scaffolded=True, lang=lang
        )
        keys = std_keys
    elif strategy_category in ("assessment", "quiz"):
        s_obj = {"name": "Section Check & Quiz", "short_name": "Section Assessment", "description": "Reading check and critical viewing questions"}
        std_code = "CCSS RH.6-8.1"
        if is_es:
            q1 = kb.get("say_something_q", "¿Cuál fue el acontecimiento histórico más importante explicado en esta sección?")
            comp_md_std = (
                f"**Verificación de lectura y síntesis de la sección:**\n\n"
                f"1. **Pregunta de verificación:** {q1}\n"
                f"_________________________________________________________________________________\n"
                f"_________________________________________________________________________________\n\n"
                "2. **Observación crítica y razonamiento histórico:** ¿De qué manera estos acontecimientos alteraron la relación entre los colonos y Gran Bretaña?\n"
                f"_________________________________________________________________________________\n"
                f"_________________________________________________________________________________\n"
            )
            comp_md_scaf = comp_md_std + "\n*Inicio de oración: Después de que ocurrieron estos hechos, los colonos respondieron...*"
            keys = [
                f"Pregunta de verificación 1: {kb.get('reading_check_a', 'Los colonos se opusieron a las políticas.')}",
                f"Observación crítica / Síntesis 2: {kb.get('critical_viewing_a', 'Las tensiones aumentaron.')}",
            ]
        else:
            q1 = kb.get("say_something_q", "What was the most important historical development explained in this section?")
            comp_md_std = (
                f"**Section Reading Check & Synthesis:**\n\n"
                f"1. **Reading Check Question:** {q1}\n"
                f"_________________________________________________________________________________\n"
                f"_________________________________________________________________________________\n\n"
                "2. **Critical Viewing & Historical Reasoning:** How did these historical developments alter the relationship between American colonists and Great Britain?\n"
                f"_________________________________________________________________________________\n"
                f"_________________________________________________________________________________\n"
            )
            comp_md_scaf = comp_md_std + "\n*Sentence Starter: After these events occurred, colonists responded by...*"
            keys = [
                f"Reading Check Question 1: {kb.get('reading_check_a', 'Colonists resisted British policies.')}",
                f"Critical Viewing / Synthesis Question 2: {kb.get('critical_viewing_a', 'Tensions escalated leading toward revolution.')}",
            ]
    else:
        s_obj = {"name": "Strategy Model", "short_name": "Strategy", "description": ""}
        std_code = "CCSS ELA-History"
        comp_md_std = ""
        comp_md_scaf = ""
        keys = []

    strategy_name = s_obj.get("short_name", s_obj.get("name", "Strategy"))
    if strategy_category in ("critical_thinking", "crit"):
        if strategy_code == "crit_02_read_and_infer_menu":
            clean_strat_focus = t("crit_menu_focus", lang=lang)
        elif strategy_code == "crit_03_problem_solution":
            clean_strat_focus = t("crit_prob_sol_focus", lang=lang)
        elif strategy_code == "crit_04_dok_questions":
            clean_strat_focus = t("crit_dok_focus", lang=lang)
        else:
            clean_strat_focus = t("crit_focus_focus", lang=lang)
        localized_strat_focus = clean_strat_focus
    else:
        clean_strat_focus = (
            s_obj.get("name", strategy_name)
            .replace("Optional TWR: ", "")
            .replace("Optional TWR:", "")
            .replace("TWR: ", "")
            .strip()
        )
        localized_strat_focus = get_localized_strategy_name(clean_strat_focus, lang=lang)
    localized_strat_name = get_localized_strategy_name(strategy_name, lang=lang)

    # Standard Handout (standards excluded from student materials)
    if is_es:
        std_blocks = [
            f"## Sección {sec_code}: {sec_title} (págs. {pp})",
            f"> **Enfoque de la estrategia:** {localized_strat_focus}",
            "",
            comp_md_std,
            "",
            f"[GRADE_BOX: Sec {sec_code}   _____/100]",
        ]
    else:
        std_blocks = [
            f"## Section {sec_code}: {sec_title} (Textbook pp. {pp})",
            f"> **Strategy Focus:** {clean_strat_focus}",
            "",
            comp_md_std,
            "",
            f"[GRADE_BOX: Sec {sec_code}   _____/100]",
        ]
    fitted_std, _ = enforce_page_budget_guardrail(
        sanitize_aesthetics("\n\n".join(b for b in std_blocks if b.strip())), target_pages=1
    )

    # Scaffolded Handout (standards excluded from student materials)
    if is_es:
        scaf_blocks = [
            f"## Sección {sec_code}: {sec_title} (págs. {pp}) *(Edición con apoyo didáctico)*",
            f"> **Enfoque de la estrategia:** {localized_strat_focus}",
            "",
            comp_md_scaf,
            "",
            f"[GRADE_BOX: Sec {sec_code}   _____/100]",
        ]
    else:
        scaf_blocks = [
            f"## Section {sec_code}: {sec_title} (Textbook pp. {pp}) *(Scaffolded Support)*",
            f"> **Strategy Focus:** {clean_strat_focus}",
            "",
            comp_md_scaf,
            "",
            f"[GRADE_BOX: Sec {sec_code}   _____/100]",
        ]
    fitted_scaf, _ = enforce_page_budget_guardrail(
        sanitize_aesthetics("\n\n".join(b for b in scaf_blocks if b.strip())), target_pages=1
    )

    # Authentic 8th-Grade Student Exemplar & Answer Key
    if is_es:
        exemplar_blocks = [
            f"# Modelo y clave de respuestas para el docente: Sec. {sec_code} — {localized_strat_name}",
            f"**Referencia del libro:** págs. {pp}  |  **Estándar:** {std_code}  |  **Puntuación:** 100/100",
            "",
            "### Respuesta modelo auténtica de estudiante de 8.º grado",
            f"> *Muestra de respuesta del estudiante para la Sección {sec_code}:*",
            "",
        ]
    else:
        exemplar_blocks = [
            f"# Student Exemplar & Answer Key: Sec. {sec_code} — {strategy_name}",
            f"**Textbook Reference:** pp. {pp}  |  **Target Standard:** {std_code}  |  **Score:** 100/100",
            "",
            "### Authentic 8th-Grade Student Model Response",
            f"> *Student Response Sample for Section {sec_code}:*",
            "",
        ]
    for k_item in keys:
        exemplar_blocks.append(f"- **{k_item}**")

    if kb.get("printed_main_idea"):
        ground_lbl = f"*Fundamentación en el libro de texto (pág. {section_meta.get('start_page', '')}):*" if is_es else f"*Textbook Source Grounding (p. {section_meta.get('start_page', '')}):*"
        exemplar_blocks.append(f"\n{ground_lbl} \"{kb['printed_main_idea']}\"")

    exemplar_md = "\n\n".join(exemplar_blocks)

    return {
        "student_standard_md": fitted_std,
        "student_scaffolded_md": fitted_scaf,
        "exemplar_md": exemplar_md,
        "strategy_name": localized_strat_name,
        "standard_code": std_code,
        "section_code": sec_code,
        "section_title": sec_title,
        "printed_pages": pp,
        "chapter_num": ch_num,
        "keys": keys,
        "lang": lang,
    }


def build_multi_section_strategy_handout(
    section_metas: List[Dict[str, Any]],
    strategy_code: str = "ro_02_multi_section_cause_effect",
    is_scaffolded: bool = False,
    lang: str = "en",
) -> Dict[str, Any]:
    """
    Builds a standalone multi-section Cause & Effect synthesis worksheet spanning 2 to 3 sections.
    Each section contributes its two authentic blue subheadings (4 to 6 rows total).
    Standard Edition provides alternating blank response lines.
    Scaffolded Edition provides authentic sentence starters with ZERO text/answer leaks.
    Supports English ('en') and authentic academic Spanish ('es').
    """
    is_es = (lang == "es")
    if not section_metas or len(section_metas) < 2:
        raise ValueError("Multi-section strategy requires at least 2 sections.")

    # Constrain to at most 3 sections (4 to 6 rows total) to guarantee a 1-page fit
    selected_metas = section_metas[:3]

    rows_data: List[Dict[str, str]] = []
    localized_metas: List[Dict[str, Any]] = []

    for s_meta in selected_metas:
        if is_es:
            s_meta = get_localized_section_meta(s_meta, lang="es")
        localized_metas.append(s_meta)

        md_text = ""
        if s_meta.get("md_file"):
            md_p = Path(s_meta["md_file"])
            if md_p.exists():
                md_text = md_p.read_text(encoding="utf-8")

        kb = build_dynamic_section_knowledge(s_meta, md_text, lang=lang)
        sec_code = str(s_meta["section_code"])
        clean_subs = [s for s in kb.get("subheadings", []) if not NON_BLUE_SUBHEADINGS_REGEX.search(s.get("name", ""))][:2]

        for s_idx, sh in enumerate(clean_subs, start=1):
            rows_data.append({
                "sec_code": sec_code,
                "sh_name": sh["name"],
                "cause": sh["cause"],
                "effect": sh["effect"],
                "citation": sh.get("citation", f'[Sec {sec_code}, ¶1–2]'),
            })

    first_sec = localized_metas[0]
    last_sec = localized_metas[-1]
    sec_range = f"{first_sec['section_code']}–{last_sec['section_code']}"
    pp_range = f"{first_sec['start_page']}–{last_sec['end_page']}"
    ch_num = first_sec["chapter_num"]
    ch_title = first_sec.get("chapter_title", "")
    std_code = "CCSS RH.6-8.5"

    if is_es:
        title_line = f"## Secciones {sec_range}: {ch_title} (págs. {pp_range})"
        strat_focus = f"> **Enfoque de la estrategia:** Síntesis de causa y efecto multisección (Flujo de {len(selected_metas)} secciones)"
        dir_text = (
            f"**Instrucciones:** A medida que repasas las secciones indicadas (págs. {pp_range}), "
            f"analiza cómo los acontecimientos clave crearon causas y efectos a lo largo de la historia. "
            f"Completa la causa o el efecto que falta para cada subtítulo histórico a continuación:"
        )
        col_sec = "Sección y subtítulo"
        col_cause = "Causa histórica (Acción / Política / Acontecimiento)"
        col_effect = "Efecto histórico (Reacción / Resultado)"
        eff_lbl = "Efecto"
        cause_lbl = "Causa"
        res_lbl = "Como resultado,"
        bec_lbl = "Porque"
        grade_text = f"[GRADE_BOX: Sec {sec_range}   _____/100]"
        strategy_name = "Causa y efecto multisección"
    else:
        title_line = f"## Sections {sec_range}: {ch_title} (pp. {pp_range})"
        strat_focus = f"> **Strategy Focus:** Multi-Section Cause & Effect Synthesis ({len(selected_metas)}-Spread Flow)"
        dir_text = (
            f"**Directions:** As you read across the selected section spreads (pp. {pp_range}), "
            f"analyze how key events created causes and effects that shaped history. "
            f"Complete the missing cause or effect for each historical subheading below:"
        )
        col_sec = "Section & Subheading"
        col_cause = "Historical Cause (Action / Policy / Event)"
        col_effect = "Historical Effect (Reaction / Outcome)"
        eff_lbl = "Effect"
        cause_lbl = "Cause"
        res_lbl = "As a result,"
        bec_lbl = "Because"
        grade_text = f"[GRADE_BOX: Sec {sec_range}   _____/100]"
        strategy_name = "Multi-Section Cause & Effect"

    table_header = [
        f"| {col_sec} | {col_cause} | {col_effect} |",
        "| :--- | :--- | :--- |",
    ]

    std_rows: List[str] = []
    scaf_rows: List[str] = []
    ex_rows: List[str] = []
    key_items: List[str] = []

    for idx, row in enumerate(rows_data, start=1):
        sec_prefix = _table_cell_safe(f"**Sec {row['sec_code']}**<br>{row['sh_name']}")

        # Alternating: Odd rows prompt Effect; Even rows prompt Cause
        if idx % 2 == 1:
            cause_cell_std = _table_cell_safe(row["cause"])
            cause_cell_scaf = _table_cell_safe(row["cause"])
            cause_cell_ex = _table_cell_safe(row["cause"])

            effect_cell_std = f"**{eff_lbl} {idx}:**<br>________________________________________<br>________________________________________"
            effect_cell_scaf = f"**{eff_lbl} {idx}:** *{res_lbl}* _____________________________<br>______________________________________________________"
            effect_cell_ex = _table_cell_safe(f"**{eff_lbl} {idx}:** {row['effect']} {row['citation']}")

            key_items.append(f"Row {idx} Effect (Sec {row['sec_code']} • {row['sh_name']}): {row['effect']} {row['citation']}")
        else:
            effect_cell_std = _table_cell_safe(row["effect"])
            effect_cell_scaf = _table_cell_safe(row["effect"])
            effect_cell_ex = _table_cell_safe(row["effect"])

            cause_cell_std = f"**{cause_lbl} {idx}:**<br>________________________________________<br>________________________________________"
            cause_cell_scaf = f"**{cause_lbl} {idx}:** *{bec_lbl}* _____________________________<br>______________________________________________________"
            cause_cell_ex = _table_cell_safe(f"**{cause_lbl} {idx}:** {row['cause']} {row['citation']}")

            key_items.append(f"Row {idx} Cause (Sec {row['sec_code']} • {row['sh_name']}): {row['cause']} {row['citation']}")

        std_rows.append(f"| {sec_prefix} | {cause_cell_std} | {effect_cell_std} |")
        scaf_rows.append(f"| {sec_prefix} | {cause_cell_scaf} | {effect_cell_scaf} |")
        ex_rows.append(f"| {sec_prefix} | {cause_cell_ex} | {effect_cell_ex} |")

    std_md = "\n".join([
        title_line,
        "",
        strat_focus,
        "",
        dir_text,
        "",
        *table_header,
        *std_rows,
        "",
        grade_text,
    ])

    scaf_tag = " (Edición con apoyo didáctico)" if is_es else " (Scaffolded Support)"
    scaf_title = title_line.replace(f" ({'págs.' if is_es else 'pp.'}", f"{scaf_tag} ({'págs.' if is_es else 'pp.'}")
    scaf_md = "\n".join([
        scaf_title,
        "",
        strat_focus,
        "",
        dir_text,
        "",
        *table_header,
        *scaf_rows,
        "",
        grade_text,
    ])

    if is_es:
        ex_header = f"# Modelo y clave de respuestas para el docente: Sec. {sec_range} — {strategy_name}"
        ex_ref = f"**Referencia del libro:** págs. {pp_range}  |  **Estándar:** {std_code}  |  **Puntuación:** 100/100"
        ex_callout = (
            f"> **Síntesis histórica de la era:** A lo largo de las secciones {sec_range}, "
            f"los acontecimientos descritos demuestran cómo las decisiones iniciales crearon reacciones en cadena "
            f"que aumentaron los conflictos y transformaron la nación."
        )
        key_heading = f"### Clave de respuestas y citas del libro de texto (Secciones {sec_range}: págs. {pp_range})"
    else:
        ex_header = f"# Student Exemplar & Answer Key: Sec. {sec_range} — {strategy_name}"
        ex_ref = f"**Textbook Reference:** pp. {pp_range}  |  **Target Standard:** {std_code}  |  **Score:** 100/100"
        ex_callout = (
            f"> **Historical Era Synthesis:** Across sections {sec_range}, "
            f"these developments demonstrate how initial policies and actions created a cascading chain of cause and effect "
            f"that heightened tensions and transformed the nation."
        )
        key_heading = f"### Clipboard Answer Key & Exact Citations (Sections {sec_range}: pp. {pp_range})"

    ex_md = "\n".join([
        ex_header,
        ex_ref,
        "",
        ex_callout,
        "",
        *table_header,
        *ex_rows,
        "",
        "---",
        key_heading,
        *[f"- **{item.split(':', 1)[0]}:** {item.split(':', 1)[1].strip()}" for item in key_items],
    ])

    fitted_std, _ = enforce_page_budget_guardrail(sanitize_aesthetics(std_md), target_pages=1)
    fitted_scaf, _ = enforce_page_budget_guardrail(sanitize_aesthetics(scaf_md), target_pages=1)

    return {
        "student_standard_md": fitted_std,
        "student_scaffolded_md": fitted_scaf,
        "exemplar_md": ex_md,
        "strategy_name": strategy_name,
        "section_code": sec_range,
        "section_title": ch_title,
        "printed_pages": pp_range,
        "chapter_num": ch_num,
        "keys": key_items,
        "lang": lang,
    }



# ─────────────────────────────────────────────────────────────────────────────
# CHAPTER-LEVEL STUDENT BOOKLET, COVER TRACKER & MASTER CLIPBOARD KEY BUILDERS
# ─────────────────────────────────────────────────────────────────────────────

def build_chapter_student_booklet(
    chapter_num: int,
    chapter_title: str,
    section_packets: List[Dict[str, Any]],
    blueprint: Dict[str, Any],
    edition: str = "standard"
) -> str:
    """
    Compiles the complete Chapter Student Packet Booklet (either 'standard' or 'scaffolded' edition):
      - Configurable Front Cover Page:
          * 'central_idea_tracker': Chapter Essential Question + 1-row-per-section Central Idea Study Guide Tracker
          * 'score_checklist': Section Completion & Score/Stamp Summary Table
          * 'none': Starts directly with the first selected section
      - Auto-aligned [PAGE_BREAK] dividers between every page so double-sided printing is 100% clean.
    """
    ch_std = CHAPTER_STANDARDS_MAP.get(str(chapter_num), CHAPTER_STANDARDS_MAP["5"])
    eq = ch_std.get("essential_question", "What key historical developments shaped this era?")
    cover_mode = blueprint.get("cover_page_mode", "central_idea_tracker")
    is_scaf = (edition == "scaffolded")
    ed_badge = " (Scaffolded Support Edition)" if is_scaf else ""

    all_blocks: List[str] = []

    if cover_mode != "none" and section_packets:
        cover_lines = [
            f"# Chapter {chapter_num}: {chapter_title} — Student Packet{ed_badge}",
            f"**Chapter Essential Question:** *{eq}*",
        ]
        if cover_mode == "central_idea_tracker":
            cover_lines.extend([
                "**Chapter Central Idea Study Guide Tracker:** After completing each section in this packet, write your **1-sentence Central Idea takeaway** in the table below. By the end of the chapter, this cover page becomes your complete study guide!",
                "[CENTER_HEADING: Chapter Central Idea Study Guide & Section Tracker]",
                "| Section & Pages | My 1-Sentence Central Idea Takeaway (Study Guide Log) | Teacher Stamp / Score |",
                "| :--- | :--- | :--- |",
            ])
            for pkt in section_packets:
                sc = pkt["section_code"]
                stitle = pkt["section_title"]
                pp = pkt["printed_pages"]
                cover_lines.append(
                    f"| **Sec. {sc}:** {stitle}<br>*(pp. {pp})* | ________________________________________________________________<br>________________________________________________________________ | __________ |"
                )
        else:
            cover_lines.extend([
                "**Packet Instructions:** Complete each section as we read together in class and record your scores or stamps below.",
                "[CENTER_HEADING: Chapter Section Completion & Score Table]",
                "| Section | Section Title & Textbook Pages | Active Reading & Central Idea | Score / Stamp |",
                "| :--- | :--- | :--- | :--- |",
            ])
            for pkt in section_packets:
                sc = pkt["section_code"]
                stitle = pkt["section_title"]
                pp = pkt["printed_pages"]
                rec = pkt["recommendations"]
                cover_lines.append(
                    f"| **Sec. {sc}** | {stitle} (pp. {pp}) | {rec['reading_organizer_short']} + {rec['central_idea_short']} | __________ |"
                )

        all_blocks.append("\n".join(cover_lines).strip())

    for pkt in section_packets:
        md_key = "student_scaffolded_md" if is_scaf else "student_standard_md"
        all_blocks.append(pkt[md_key].strip())

    return "\n\n[PAGE_BREAK]\n\n".join(all_blocks)


def build_chapter_master_teacher_plan(
    chapter_num: int,
    chapter_title: str,
    section_packets: List[Dict[str, Any]],
    blueprint: Dict[str, Any]
) -> str:
    """
    Compiles the Chapter Master Teacher Plan & All-in-One Clipboard Answer Key:
      1. Compact Standards Alignment Table (OSPI 8th Grade Social Studies + Supporting ELA Central Idea Standards)
      2. Chapter Pacing & Strategy Matrix across all teacher-selected sections
      3. All-in-One Clipboard Answer Key with exemplar Central Ideas and exact [p. XXX, "SUBHEADING", ¶Y] citations
    """
    ch_std = CHAPTER_STANDARDS_MAP.get(str(chapter_num), CHAPTER_STANDARDS_MAP["5"])
    eq = ch_std.get("essential_question", "")
    pages_per_sec = blueprint.get("pages_per_section", 1)
    total_student_pages = len(section_packets) * pages_per_sec + (1 if blueprint.get("cover_page_mode") != "none" else 0)

    lines = [
        f"# Master Teacher Plan & Clipboard Answer Key: Chapter {chapter_num:02d} — {chapter_title}",
        f"**Essential Question:** *{eq}*  |  **Selected Sections:** {len(section_packets)}  |  **Student Booklet Length:** {total_student_pages} Pages ({(total_student_pages + 1) // 2} Sheets Double-Sided)",
        "",
        "### Chapter Standards Alignment (OSPI Social Studies & Supporting ELA Central Idea)",
        "| Standard Category | Aligned Standards |",
        "| :--- | :--- |",
        f"| **OSPI 8th Grade Social Studies** | {'<br>'.join(ch_std.get('ospi_standards', []))} |",
        f"| **Supporting ELA (Central Idea & Literacy)** | {'<br>'.join(ch_std.get('ela_support_standards', []))} |",
        "",
        "### Chapter Section Scope & Strategy Matrix (40-Minute Daily Pacing)",
        "| Section & Pages | Official Vocab | Active Reading Organizer | Central Idea Template | Anti-Copycat Mode |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]

    for pkt in section_packets:
        ce = pkt["clipboard_entry"]
        v_str = ", ".join(ce["vocab_words"]) if ce["vocab_words"] else "Embedded in reading"
        lines.append(
            f"| **Sec. {ce['section_code']}:** {ce['section_title']} (pp. {ce['printed_pages']}) | *{v_str}* | {ce['reading_organizer_short']} | {ce['central_idea_short']} | {ce['anti_copycat_short']} |"
        )

    lines.extend([
        "",
        "[PAGE_BREAK]",
        "",
        "# All-in-One Teacher Clipboard Answer Key (With Exact Page & Paragraph Citations)",
        "**How to Use During Your 40-Minute Class:** Carry this single condensed guide on your clipboard while students read and work. Every answer includes the exact **[Page #, Subheading, Paragraph ¶]** locator so you can immediately point any stuck student to the exact paragraph in the textbook.",
        "",
    ])

    for pkt in section_packets:
        ce = pkt["clipboard_entry"]
        lines.append(f"## Sec. {ce['section_code']}: {ce['section_title']} (Textbook pp. {ce['printed_pages']})")
        lines.append(f"- **Printed Textbook Main Idea (p. {ce['printed_pages'].split('–')[0]}):** *\"{ce['printed_main_idea']}\"*")
        lines.append(f"- **Exemplar Central Idea Takeaway:** **{ce['exemplar_central_idea']}**")
        for item in ce["key_items"]:
            lines.append(f"  - {item}")
        lines.append("")

    return sanitize_aesthetics("\n".join(lines))


# ─────────────────────────────────────────────────────────────────────────────
# END-OF-CHAPTER CENTRAL IDEA REVIEW & ASSESSMENT GENERATOR
# ─────────────────────────────────────────────────────────────────────────────

def build_chapter_review_and_assessment(
    chapter_num: int,
    chapter_title: str,
    section_packets: List[Dict[str, Any]],
    chapter_review_data: Optional[Dict[str, Any]] = None
) -> Dict[str, str]:
    """
    Generates an End-of-Chapter Central Idea Review & Assessment (Standard Test,
    Scaffolded Test with Word Bank & Sentence Stems, and Teacher Answer Key) built
    directly from the sections the teacher selected for the chapter packet plus the
    official textbook Chapter Review (pp. 212–213).
    """
    ch_std = CHAPTER_STANDARDS_MAP.get(str(chapter_num), CHAPTER_STANDARDS_MAP["5"])
    eq = ch_std.get("essential_question", "")

    all_vocab = []
    seen_v = set()
    for pkt in section_packets:
        for w in pkt["clipboard_entry"]["vocab_words"]:
            if w.lower() not in seen_v:
                all_vocab.append(w)
                seen_v.add(w.lower())

    def _build_test_md(is_scaf: bool) -> str:
        badge = " *(Scaffolded Edition)*" if is_scaf else ""
        t_lines = [
            f"# Chapter {chapter_num}: {chapter_title} — Central Idea Review & Assessment{badge}",
            f"**Chapter Essential Question:** *{eq}*",
            "",
            "### Part 1: Key Historical Vocabulary in Context",
            "**Directions:** Complete each historical statement using the correct vocabulary term from this chapter.",
        ]
        if is_scaf or all_vocab:
            t_lines.append(f"**Word Bank:** *{', '.join(all_vocab[:8] if all_vocab else ['militia', 'revenue', 'tyranny', 'boycott', 'unalienable rights', 'Loyalists'])}*")
        t_lines.append("")

        for idx, pkt in enumerate(section_packets[:5], start=1):
            ce = pkt["clipboard_entry"]
            target_w = ce["vocab_words"][0] if ce["vocab_words"] else "key concept"
            t_lines.append(
                f"{idx}. In Section {ce['section_code']} (*{ce['section_title']}*, pp. {ce['printed_pages']}), the term **_________________________** was important because:"
            )
            if is_scaf:
                t_lines.append(f"*Hint: Think about {ce['printed_main_idea'][:55]}...*")
            t_lines.append(SOLID_LINE)

        t_lines.extend([
            "",
            "### Part 2: Section Central Ideas & Supporting Evidence",
            "**Directions:** For each section we studied in our packet, state the **Central Idea** and cite 1 supporting historical fact.",
            "| Section Studied | Central Idea & Supporting Historical Detail |",
            "| :--- | :--- |",
        ])
        for pkt in section_packets[:6]:
            ce = pkt["clipboard_entry"]
            if is_scaf:
                cell_p = f"<b>Central Idea:</b> <i>{ce['exemplar_central_idea'][:42]}...</i><br><b>Supporting Historical Detail:</b> ____________________________________"
            else:
                cell_p = "<b>1. Central Idea:</b> ____________________________________<br><b>2. Supporting Historical Detail:</b> ____________________________________"
            t_lines.append(f"| **Sec. {ce['section_code']}:** {ce['section_title']} *(pp. {ce['printed_pages']})* | {cell_p} |")

        t_lines.extend([
            "",
            "### Part 3: Chapter Essential Question & Historical Thinking Synthesis",
            f"**Synthesis Prompt:** *{eq}* Answer in a 3-sentence **Claim–Evidence–Reasoning (CER)** paragraph connecting at least **two sections** from your Chapter {chapter_num} packet.",
        ])
        if is_scaf:
            t_lines.extend([
                "- **CLAIM (Answer the Essential Question):** *British policies after 1763 led the colonies to declare independence because* _________________________________________________________",
                "- **EVIDENCE (Cite 2 specific laws or events from our packet):** *First, in Section ____, Britain passed _________________________. Second, in Section ____, _________________________.*",
                "- **REASONING (Explain why this led to 1776):** *These events convinced colonists that* _________________________________________________________",
            ])
        else:
            t_lines.extend([SOLID_LINE, SOLID_LINE, SOLID_LINE, SOLID_LINE])

        return sanitize_aesthetics("\n".join(t_lines))

    key_lines = [
        f"# Teacher Answer Key: Chapter {chapter_num} Central Idea Review & Assessment",
        f"**Essential Question:** *{eq}*",
        "",
        "### Part 1 & Part 2 Answer Key (By Active Section)",
    ]
    for pkt in section_packets:
        ce = pkt["clipboard_entry"]
        key_lines.append(
            f"- **Sec. {ce['section_code']} ({ce['section_title']}, pp. {ce['printed_pages']}):** "
            f"Vocab: *{', '.join(ce['vocab_words'])}* | **Central Idea:** {ce['exemplar_central_idea']}"
        )

    if chapter_review_data and chapter_review_data.get("questions"):
        key_lines.extend([
            "",
            f"### Official Textbook Chapter {chapter_num} Review Questions (pp. {chapter_review_data.get('printed_pages', '')})",
        ])
        for q in chapter_review_data["questions"][:10]:
            key_lines.append(f"- **Q{q['num']}:** {q['question']}")

    return {
        "standard_test_md": _build_test_md(is_scaf=False),
        "scaffolded_test_md": _build_test_md(is_scaf=True),
        "teacher_key_md": sanitize_aesthetics("\n".join(key_lines)),
    }


# ─────────────────────────────────────────────────────────────────────────────
# MAJOR-SECTION 2-PAGE SPREAD PACKING & COMPACT MULTI-SECTION ENGINE
# ─────────────────────────────────────────────────────────────────────────────

PACKED_PAGE_BUDGET_UNITS = 30.0
LEFT_PAGE_HEADER_OVERHEAD_UNITS = 2.2

DEFAULT_SPREAD_STRATEGY_ROTATION: List[Tuple[str, str]] = [
    ("reading_organizer", "read_01_cause_effect"),
    ("central_idea", "ci_01_subheading_gist"),
    ("central_idea", "ci_03_what_so_what"),
    ("reading_organizer", "read_04_sequence_timeline"),
    ("twr", "twr_because_but_so"),
    ("reading_organizer", "read_02_say_something"),
]


def get_major_section_key(section_meta: Dict[str, Any]) -> str:
    """Extracts the major section group prefix (e.g., '1.1' -> '1', '2.4' -> '2', 'DOI' -> 'DOI')."""
    code = str(section_meta.get("section_code", "")).strip()
    if "." in code:
        return code.split(".", 1)[0].strip()
    return code or "1"


def group_sections_by_major(sections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Groups a chapter's ordered subsections by their major section prefix.
    Returns a list of dicts:
      {"major_key": "1", "codes_range": "1.1–1.4", "label": "Section 1 (1.1–1.4)", "sections": [...]}
    """
    groups: List[Dict[str, Any]] = []
    by_key: Dict[str, Dict[str, Any]] = {}
    for sec in sections or []:
        mkey = get_major_section_key(sec)
        if mkey not in by_key:
            entry = {"major_key": mkey, "sections": []}
            by_key[mkey] = entry
            groups.append(entry)
        by_key[mkey]["sections"].append(sec)

    for g in groups:
        secs = g["sections"]
        first_c = str(secs[0].get("section_code", g["major_key"]))
        last_c = str(secs[-1].get("section_code", g["major_key"]))
        codes_range = first_c if first_c == last_c else f"{first_c}–{last_c}"
        g["codes_range"] = codes_range
        if g["major_key"].isdigit():
            g["label"] = f"Section {g['major_key']} ({codes_range})"
        else:
            g["label"] = f"{secs[0].get('title', g['major_key'])} ({codes_range})"
    return groups


def get_page_blocks(page_cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Normalizes any tray page dict (either new multi-block packed format or legacy flat dict)
    into its list of subsection block configs.
    """
    if not isinstance(page_cfg, dict):
        return []
    blocks = page_cfg.get("blocks")
    if isinstance(blocks, list) and blocks:
        return blocks
    if page_cfg.get("section_meta"):
        return [
            {
                "section_meta": page_cfg["section_meta"],
                "strategy_type": page_cfg.get("strategy_type", "central_idea"),
                "strategy_code": page_cfg.get("strategy_code", "ci_01_subheading_gist"),
                "is_scaffolded": bool(page_cfg.get("is_scaffolded", False)),
                "raw_passage_md": page_cfg.get("raw_passage_md", ""),
                "selected_paragraphs": page_cfg.get("selected_paragraphs"),
                "cloze_density": page_cfg.get("cloze_density", "standard"),
            }
        ]
    return []


def estimate_subsection_block_units(
    block_cfg: Dict[str, Any],
    blocks_on_page: int = 2,
) -> float:
    """
    Estimates the vertical layout height (in layout units, where 1 Letter page ~ 30 units)
    for a subsection block based on its section content length and chosen strategy.
    """
    s_meta = block_cfg.get("section_meta") or {}
    s_code = str(block_cfg.get("strategy_code", "ci_01_subheading_gist"))
    raw_md = block_cfg.get("raw_passage_md", "") or ""
    if not raw_md and s_meta.get("md_file"):
        md_p = Path(s_meta["md_file"])
        if md_p.exists():
            try:
                raw_md = md_p.read_text(encoding="utf-8")
            except Exception:
                raw_md = ""

    # Count blue subheadings (1 vs 2) to reflect genuine section length differences
    sub_count = 2
    sec_code_str = str(s_meta.get("section_code", ""))
    if s_meta.get("chapter_num") == 5 and sec_code_str in CHAPTER_5_KNOWLEDGE_BASE:
        sub_count = max(1, min(2, len(CHAPTER_5_KNOWLEDGE_BASE[sec_code_str].get("subheadings", []))))
    elif raw_md:
        found_sh = re.findall(r"^####\s+\d+\.", raw_md, flags=re.MULTILINE)
        if found_sh:
            sub_count = max(1, min(2, len(found_sh)))

    vocab_count = min(4, len(s_meta.get("official_vocab") or []))

    # Strategy base height profiles (calibrated for compact stacked rendering)
    if s_code == "read_06_whole_section_cloze":
        base = 14.5 if blocks_on_page <= 2 else 10.2
    elif s_code in ("crit_04_dok_questions", "crit_02_read_and_infer_menu"):
        base = 15.0 if sub_count >= 2 else 12.5
    elif s_code in ("crit_01_read_and_infer_focus", "ci_04_cer_paragraph", "pmi_02_subheading_focus"):
        base = 13.5 if sub_count >= 2 else 11.0
    elif s_code in ("read_01_cause_effect", "read_04_sequence_timeline", "read_05_compare_perspectives", "crit_03_problem_solution"):
        base = 12.8 if sub_count >= 2 else 9.8
    elif s_code in ("ci_01_subheading_gist", "ci_02_box_and_bullets", "read_02_say_something", "twr_because_but_so", "twr_kernel_expansion"):
        base = 12.4 if sub_count >= 2 else 9.6
    elif s_code in ("vocab_deep_dive",):
        base = 8.5 + (vocab_count * 1.1)
    elif s_code in ("ci_03_what_so_what", "pmi_01_prove_it", "pmi_03_upgrade_it", "read_03_cloze_guided", "twr_subordinating", "twr_appositives", "section_assessment"):
        base = 10.8 if sub_count >= 2 else 8.8
    else:
        base = 12.0 if sub_count >= 2 else 9.5

    # Tighter compaction kicks in automatically when 3+ blocks share one page
    if blocks_on_page >= 3:
        base *= 0.78

    return round(base, 1)


def estimate_page_fill_pct(page_cfg: Dict[str, Any]) -> Tuple[float, float, int]:
    """
    Returns (used_units, budget_units, fill_pct) for a tray page so the UI can display
    a live page-capacity indicator.
    """
    blocks = get_page_blocks(page_cfg)
    n_blocks = len(blocks)
    if n_blocks == 0:
        return 0.0, PACKED_PAGE_BUDGET_UNITS, 0

    side = page_cfg.get("spread_side", "left")
    header_overhead = LEFT_PAGE_HEADER_OVERHEAD_UNITS if side == "left" else 1.0
    if n_blocks == 1:
        used = header_overhead + estimate_subsection_block_units(blocks[0], blocks_on_page=1)
    else:
        used = header_overhead + sum(estimate_subsection_block_units(b, blocks_on_page=n_blocks) for b in blocks)
    pct = int(round((used / PACKED_PAGE_BUDGET_UNITS) * 100))
    return round(used, 1), PACKED_PAGE_BUDGET_UNITS, pct


def auto_pack_major_section_spread(
    blocks: List[Dict[str, Any]],
    spread_id: str = "",
    major_key: str = "",
) -> List[Dict[str, Any]]:
    """
    Automatically partitions an ordered list of subsection blocks from a major section
    across a 2-page spread (Left Page = Page 1, Right Page = Page 2) based on estimated
    content length. Page 1 accounts for the student Name/Date header overhead so longer
    groups naturally flow like [1.1, 1.2] on Page 1 and [1.3, 1.4, 1.5] on Page 2.
    """
    if not blocks:
        return []

    n = len(blocks)
    if not major_key:
        major_key = get_major_section_key(blocks[0].get("section_meta", {}))
    if not spread_id:
        ch_num = blocks[0].get("section_meta", {}).get("chapter_num", 1)
        spread_id = f"ch{ch_num}_sec{major_key}"

    if n == 1:
        return [
            {
                "page_mode": "packed",
                "spread_id": spread_id,
                "spread_side": "left",
                "major_section": major_key,
                "blocks": [blocks[0]],
            }
        ]

    # Evaluate every chronological split point k (1..n-1) using natural block height (blocks_on_page=2)
    # so 4 subsections balance cleanly as 2+2 and 5 subsections balance as 2+3 (accounting for Left Page header).
    best_k = max(1, n // 2)
    best_score = (9999.0, 9999.0)
    for k in range(1, n):
        left_b = blocks[:k]
        right_b = blocks[k:]
        left_load = LEFT_PAGE_HEADER_OVERHEAD_UNITS + sum(
            estimate_subsection_block_units(b, blocks_on_page=2) for b in left_b
        )
        right_load = 1.0 + sum(
            estimate_subsection_block_units(b, blocks_on_page=2) for b in right_b
        )
        peak = max(left_load, right_load)
        diff = abs(left_load - right_load)
        # Mild tie-breaker favoring fewer blocks on Page 1 (which carries the student Name/Date header)
        tie_break = diff + (0.35 if len(left_b) > len(right_b) else 0.0)
        cand_score = (round(peak, 2), round(tie_break, 2))
        if cand_score < best_score:
            best_score = cand_score
            best_k = k

    return [
        {
            "page_mode": "packed",
            "spread_id": spread_id,
            "spread_side": "left",
            "major_section": major_key,
            "blocks": blocks[:best_k],
        },
        {
            "page_mode": "packed",
            "spread_id": spread_id,
            "spread_side": "right",
            "major_section": major_key,
            "blocks": blocks[best_k:],
        },
    ]


def build_major_section_spread_pages(
    sections_in_major: List[Dict[str, Any]],
    chapter_num: int,
    major_key: str,
    resolve_md_fn: Any = None,
    is_scaffolded: bool = False,
) -> List[Dict[str, Any]]:
    """
    Builds a ready-to-edit 2-page spread for a major section (e.g., Section 1: 1.1–1.5),
    assigning varied default strategies per subsection and auto-packing across Left & Right pages.
    """
    blocks: List[Dict[str, Any]] = []
    for idx, sec in enumerate(sections_in_major):
        raw_md = ""
        md_file = sec.get("md_file")
        if md_file:
            if resolve_md_fn is not None:
                p = resolve_md_fn(md_file)
                if p and p.exists():
                    raw_md = p.read_text(encoding="utf-8")
            else:
                p = Path(md_file)
                if p.exists():
                    raw_md = p.read_text(encoding="utf-8")

        s_type, s_code = DEFAULT_SPREAD_STRATEGY_ROTATION[idx % len(DEFAULT_SPREAD_STRATEGY_ROTATION)]
        blocks.append({
            "section_meta": sec,
            "strategy_type": s_type,
            "strategy_code": s_code,
            "is_scaffolded": is_scaffolded,
            "raw_passage_md": raw_md,
            "cloze_density": "standard",
            "selected_paragraphs": None,
        })

    return auto_pack_major_section_spread(
        blocks=blocks,
        spread_id=f"ch{chapter_num}_sec{major_key}",
        major_key=major_key,
    )


def _compact_markdown_for_packed_slot(
    md_body: str,
    blocks_on_page: int,
) -> str:
    """
    Compacts a subsection strategy markdown body so 2 or 3 subsections fit cleanly onto
    a single Letter page without spilling over:
      - Collapses redundant double blank writing lines in tight (3-block) slots or inside table cells
      - Removes trailing standalone [GRADE_BOX: ...] (the page has a single unified footer grade box)
      - Strips redundant top ## Section headers (each packed card renders its own sleek section bar)
    """
    cleaned = re.sub(r"(?m)^\[GRADE_BOX:[^\]]+\]\s*$", "", md_body)
    cleaned = re.sub(r"(?m)^##\s+(?:Section|Sección|Sections|Secciones)\s+[^\n]+\n*", "", cleaned)
    cleaned = re.sub(r"(?m)^>\s*\*\*(?:Strategy Focus|Enfoque de la estrategia):\*\*[^\n]*\n*", "", cleaned)

    lines = cleaned.splitlines()
    out_lines: List[str] = []
    consecutive_blank_lines = 0
    max_consec_writing = 1 if blocks_on_page >= 3 else 2

    for ln in lines:
        s = ln.strip()
        # Compact double writing lines inside markdown table cells when 2+ blocks share a page
        if s.startswith("|") and s.endswith("|"):
            # Replace triple/double <br>___ lines inside cells to keep tables crisp and half-page friendly
            if blocks_on_page >= 3:
                ln = re.sub(
                    r"(<br>\s*_{20,})\s*<br>\s*_{20,}",
                    r"\1",
                    ln,
                )
                ln = re.sub(
                    r"(_{20,})\s*<br>\s*_{20,}",
                    r"\1",
                    ln,
                )
            elif blocks_on_page == 2:
                # For 2-block pages, collapse 3+ lines in a cell to 2
                ln = re.sub(
                    r"((?:<br>)?\s*_{20,}\s*<br>\s*_{20,})\s*<br>\s*_{20,}",
                    r"\1",
                    ln,
                )
            consecutive_blank_lines = 0
            out_lines.append(ln)
            continue

        if re.match(r"^[\._]{15,}$", s):
            consecutive_blank_lines += 1
            if consecutive_blank_lines <= max_consec_writing:
                out_lines.append(ln)
            continue
        else:
            consecutive_blank_lines = 0
            out_lines.append(ln)

    result = "\n".join(out_lines)
    # Trim excessive blank newlines
    result = re.sub(r"\n{3,}", "\n\n", result).strip()
    return result


def _format_packet_footer_token(
    footer_mode: str,
    label: str,
    lang: str = "en",
) -> str:
    """Formats the page-level footer grade box according to the teacher's selected footer style."""
    if footer_mode == "none":
        return ""
    if footer_mode == "gb_02_blank_score":
        lbl = "Calificación" if lang == "es" else "Score"
        return f"[GRADE_BOX: {label}   {lbl}: _________]"
    return f"[GRADE_BOX: {label}   _____/100]"


def build_compact_subsection_block(
    block_cfg: Dict[str, Any],
    blocks_on_page: int = 2,
    lang: str = "en",
) -> Dict[str, Any]:
    """
    Generates a compact, passage-grounded student block + teacher answer key block
    for a single subsection inside a packed multi-section page.
    Supports all strategies including Half-Page CLOZE (read_06_whole_section_cloze).
    """
    is_es = (lang == "es")
    s_meta = block_cfg["section_meta"]
    if is_es:
        s_meta = get_localized_section_meta(s_meta, lang="es")

    s_type = block_cfg.get("strategy_type", "central_idea")
    s_code = block_cfg.get("strategy_code", "ci_01_subheading_gist")
    is_scaf = bool(block_cfg.get("is_scaffolded", False))
    raw_md = block_cfg.get("raw_passage_md", "") or ""
    if (not raw_md or is_es) and s_meta.get("md_file"):
        md_p = Path(s_meta["md_file"])
        if md_p.exists():
            raw_md = md_p.read_text(encoding="utf-8")

    sec_code = str(s_meta.get("section_code", "?"))
    sec_title = s_meta.get("title", "Section")
    pp = s_meta.get("printed_pages", "")

    # Half-Page CLOZE handling so CLOZE fits cleanly into a half-page (or 1/3-page) slot
    if s_code == "read_06_whole_section_cloze":
        kb = build_dynamic_section_knowledge(s_meta, raw_md, lang=lang)
        max_words = 155 if blocks_on_page <= 2 else 105
        cloze_data = build_whole_section_cloze_content(
            s_meta,
            kb,
            markdown_text=raw_md,
            lang=lang,
            selected_paragraphs=block_cfg.get("selected_paragraphs"),
            cloze_density="standard",
            compact_half_page=True,
            compact_max_words=max_words,
        )
        s_obj = get_strategy_by_code(READING_ORGANIZERS, s_code)
        strat_label = (
            "Lectura CLOZE compacta" if is_es else "Compact CLOZE Reading"
        )
        wb_str = ", ".join(cloze_data.get("word_bank", []))
        wb_count = len(cloze_data.get("word_bank", []))
        comp_qs = cloze_data.get("comp_qs") or get_section_comprehension_questions(
            s_meta, kb, lang=lang, selected_paragraphs=block_cfg.get("selected_paragraphs")
        )
        q1 = comp_qs["q1"]

        body_parts: List[str] = []
        if is_es:
            dir_line = (
                f"**Instrucciones:** Usa el banco de palabras y las págs. {pp} para completar los espacios en blanco."
                if is_scaf else
                f"**Instrucciones:** Lee las págs. {pp} del libro de texto y completa los espacios en blanco."
            )
            if is_scaf and wb_str:
                body_parts.append(f"> **Banco de palabras ({wb_count} términos):** {wb_str}")
            body_parts.append(dir_line)
            body_parts.append(cloze_data["p1_student_md"])
            if blocks_on_page <= 2:
                if is_scaf:
                    body_parts.append(
                        f"**Verificación rápida:** {q1['prompt']}\n*{q1['starter']}* ________________________________________________"
                    )
                else:
                    body_parts.append(f"**Verificación rápida:** {q1['prompt']}\n{SOLID_LINE}")
        else:
            dir_line = (
                f"**Directions:** Use the Word Bank and textbook pp. {pp} to complete the key terms below."
                if is_scaf else
                f"**Directions:** Use textbook pp. {pp} to complete the key historical terms in the passage below."
            )
            if is_scaf and wb_str:
                body_parts.append(f"> **Word Bank ({wb_count} Terms):** {wb_str}")
            body_parts.append(dir_line)
            body_parts.append(cloze_data["p1_student_md"])
            if blocks_on_page <= 2:
                if is_scaf:
                    body_parts.append(
                        f"**Quick Check:** {q1['prompt']}\n*{q1['starter']}* ________________________________________________"
                    )
                else:
                    body_parts.append(f"**Quick Check:** {q1['prompt']}\n{SOLID_LINE}")

        student_body = sanitize_aesthetics("\n\n".join(p for p in body_parts if p.strip()))

        # Teacher exemplar block for this compact CLOZE
        t_keys = list(cloze_data.get("keys", []))
        if blocks_on_page <= 2:
            t_keys.append(f"Quick Check: {q1['exemplar']}")
        ex_lines = [
            f"### Sec. {sec_code}: {sec_title} (pp. {pp}) — {strat_label}",
            *[f"- **{k}**" for k in t_keys],
            "",
            cloze_data.get("p1_exemplar_md", ""),
        ]
        teacher_body = sanitize_aesthetics("\n".join(ex_lines))

        return {
            "sec_code": sec_code,
            "sec_title": sec_title,
            "printed_pages": pp,
            "strategy_name": strat_label,
            "is_scaffolded": is_scaf,
            "student_body_md": student_body,
            "teacher_body_md": teacher_body,
            "keys": t_keys,
        }

    # Standard strategies: generate via existing 100% passage-grounded builder and compact cleanly
    handout = build_standalone_strategy_handout(
        section_meta=s_meta,
        strategy_category=s_type,
        strategy_code=s_code,
        markdown_text=raw_md,
        is_scaffolded=is_scaf,
        lang=lang,
        selected_paragraphs=block_cfg.get("selected_paragraphs"),
        cloze_density=block_cfg.get("cloze_density", "standard"),
    )
    raw_student = handout["student_scaffolded_md" if is_scaf else "student_standard_md"]
    compact_student = _compact_markdown_for_packed_slot(raw_student, blocks_on_page=blocks_on_page)

    strat_name = handout.get("strategy_name", s_code.replace("_", " ").title())
    t_keys = list(handout.get("keys", []))
    ex_lines = [
        f"### Sec. {sec_code}: {sec_title} ({'págs.' if is_es else 'pp.'} {pp}) — {strat_name}",
        *[f"- **{k}**" for k in t_keys],
    ]
    teacher_body = sanitize_aesthetics("\n".join(ex_lines))

    return {
        "sec_code": sec_code,
        "sec_title": sec_title,
        "printed_pages": pp,
        "strategy_name": strat_name,
        "is_scaffolded": is_scaf,
        "student_body_md": sanitize_aesthetics(compact_student),
        "teacher_body_md": teacher_body,
        "keys": t_keys,
    }


def build_packed_page_content(
    page_cfg: Dict[str, Any],
    footer_mode: str = "gb_01_points_stamp",
    lang: str = "en",
) -> Dict[str, Any]:
    """
    Compiles a single physical Letter page containing 1, 2, or 3+ stacked subsection blocks
    (plus its matching Teacher Answer Key page).
    - If blocks == 1 and page_mode == 'standalone': renders full standalone strategy handout.
    - If blocks == 1 and page_mode == 'packed': renders single-page spread side (with compact
      1-page CLOZE guardrail so the 2-page spread stays strictly 2 pages).
    - If blocks >= 2: renders a crisp stacked multi-section page using [PACKED_PAGE_META] and
      [PACKED_BLOCK_START] / [PACKED_BLOCK_END] markers consumed by format_booklet_for_web().
    """
    is_es = (lang == "es")
    blocks = get_page_blocks(page_cfg)
    if not blocks:
        return {
            "student_md": "## Empty Page\n\nNo subsections assigned to this page.",
            "teacher_md": "# Empty Page",
            "page_title": "Empty Page",
            "page_subtitle": "",
            "sec_codes": [],
        }

    page_mode = page_cfg.get("page_mode", "standalone")
    spread_side = page_cfg.get("spread_side", "left")
    n_blocks = len(blocks)

    # Single-block page
    if n_blocks == 1:
        b0 = blocks[0]
        s_meta = b0["section_meta"]
        s_type = b0.get("strategy_type", "central_idea")
        s_code = b0.get("strategy_code", "ci_01_subheading_gist")
        is_scaf = bool(b0.get("is_scaffolded", False))
        raw_md = b0.get("raw_passage_md", "") or ""
        sec_code = str(s_meta.get("section_code", "?"))

        # If this single block is part of a 2-page spread and uses CLOZE, keep it strictly 1 page
        if page_mode == "packed" and s_code == "read_06_whole_section_cloze":
            blk_out = build_compact_subsection_block(b0, blocks_on_page=1, lang=lang)
            loc_meta = get_localized_section_meta(s_meta, lang="es") if is_es else s_meta
            pp = loc_meta.get("printed_pages", "")
            sc_tag = (" *(Edición con apoyo didáctico)*" if is_es else " *(Scaffolded Support)*") if is_scaf else ""
            hdr_prefix = "Sección" if is_es else "Section"
            pg_lbl = f"págs. {pp}" if is_es else f"Textbook pp. {pp}"
            footer_tok = _format_packet_footer_token(footer_mode, f"Sec. {sec_code}", lang=lang)
            std_parts = [
                f"[PACKED_PAGE_META: side={spread_side} | count=1]",
                f"## {hdr_prefix} {sec_code}: {loc_meta.get('title', '')} ({pg_lbl}){sc_tag}",
                blk_out["student_body_md"],
            ]
            if footer_tok:
                std_parts.append(footer_tok)
            std_md = sanitize_aesthetics("\n\n".join(std_parts))
            tch_hdr = (
                f"# Modelo y clave de respuestas para el docente: Sec. {sec_code} — {blk_out['strategy_name']}"
                if is_es else
                f"# Student Exemplar & Answer Key: Sec. {sec_code} — {blk_out['strategy_name']}"
            )
            tch_md = sanitize_aesthetics(f"{tch_hdr}\n\n{blk_out['teacher_body_md']}")
            return {
                "student_md": std_md,
                "teacher_md": tch_md,
                "page_title": f"Sec {sec_code}",
                "page_subtitle": blk_out["strategy_name"],
                "sec_codes": [sec_code],
            }

        handout = build_standalone_strategy_handout(
            section_meta=s_meta,
            strategy_category=s_type,
            strategy_code=s_code,
            markdown_text=raw_md,
            is_scaffolded=is_scaf,
            lang=lang,
            selected_paragraphs=b0.get("selected_paragraphs"),
            cloze_density=b0.get("cloze_density", "standard"),
        )
        std_md = handout["student_scaffolded_md" if is_scaf else "student_standard_md"]
        ex_md = handout["exemplar_md"]

        # Honor footer_mode consistently
        if footer_mode == "none":
            std_md = re.sub(r"(?m)^\[GRADE_BOX:[^\]]+\]\s*$", "", std_md).strip()
        elif footer_mode == "gb_02_blank_score":
            lbl = "Calificación" if is_es else "Score"
            std_md = re.sub(r"\[GRADE_BOX:[^\]]+\]", f"[GRADE_BOX: Sec. {sec_code}   {lbl}: _________]", std_md)

        # Prefix side hint so spread Left/Right name header placement is always exact
        if page_mode == "packed":
            std_md = f"[PACKED_PAGE_META: side={spread_side} | count=1]\n\n{std_md}"

        return {
            "student_md": std_md,
            "teacher_md": ex_md,
            "page_title": f"Sec {sec_code}",
            "page_subtitle": handout.get("strategy_name", ""),
            "sec_codes": [sec_code],
        }

    # Multi-block packed page (2 or 3+ subsections stacked cleanly on 1 Letter page)
    compiled_blocks = [
        build_compact_subsection_block(b, blocks_on_page=n_blocks, lang=lang)
        for b in blocks
    ]

    sec_codes = [cb["sec_code"] for cb in compiled_blocks]
    first_meta = blocks[0]["section_meta"]
    last_meta = blocks[-1]["section_meta"]
    if is_es:
        first_meta = get_localized_section_meta(first_meta, lang="es")
        last_meta = get_localized_section_meta(last_meta, lang="es")

    ch_title = first_meta.get("chapter_title", f"Chapter {first_meta.get('chapter_num', '')}")
    major_sec = page_cfg.get("major_section") or get_major_section_key(first_meta)
    codes_label = ", ".join(sec_codes) if len(sec_codes) <= 2 else f"{sec_codes[0]}–{sec_codes[-1]}"
    start_p = first_meta.get("start_page", "")
    end_p = last_meta.get("end_page", "")
    pp_span = f"{start_p}–{end_p}" if (start_p and end_p and str(start_p) != str(end_p)) else str(start_p or first_meta.get("printed_pages", ""))

    any_scaf = any(cb["is_scaffolded"] for cb in compiled_blocks)
    all_scaf = all(cb["is_scaffolded"] for cb in compiled_blocks)
    scaf_hdr_tag = ""
    if all_scaf:
        scaf_hdr_tag = " *(Edición con apoyo didáctico)*" if is_es else " *(Scaffolded Support)*"

    if is_es:
        side_suffix = " — Parte 2" if spread_side == "right" else ""
        page_heading = f"## Secciones {codes_label}: {ch_title} (págs. {pp_span}){side_suffix}{scaf_hdr_tag}"
    else:
        side_suffix = " — Part 2" if spread_side == "right" else ""
        page_heading = f"## Sections {codes_label}: {ch_title} (pp. {pp_span}){side_suffix}{scaf_hdr_tag}"

    student_parts: List[str] = [
        f"[PACKED_PAGE_META: side={spread_side} | count={n_blocks}]",
        page_heading,
    ]
    for cb in compiled_blocks:
        safe_title = cb["sec_title"].replace("|", "-").strip()
        safe_strat = cb["strategy_name"].replace("|", "-").strip()
        ed_flag = "scaffolded" if cb["is_scaffolded"] else "standard"
        student_parts.append(
            f"[PACKED_BLOCK_START: {cb['sec_code']} | {safe_title} | {cb['printed_pages']} | {safe_strat} | {ed_flag}]\n"
            f"{cb['student_body_md']}\n"
            f"[PACKED_BLOCK_END]"
        )

    footer_tok = _format_packet_footer_token(footer_mode, f"Sec. {codes_label}", lang=lang)
    if footer_tok:
        student_parts.append(footer_tok)

    student_md = sanitize_aesthetics("\n\n".join(student_parts))

    # Matching Teacher Answer Key Page combining all blocks on this page
    if is_es:
        tch_header = f"# Modelo y clave de respuestas para el docente: Secciones {codes_label} — Hoja combinada ({n_blocks} secciones)"
        tch_ref = f"**Referencia del libro:** págs. {pp_span}  |  **Sección principal:** {major_sec}  |  **Puntuación:** 100/100"
    else:
        tch_header = f"# Student Exemplar & Answer Key: Sec. {codes_label} — Multi-Section Spread ({n_blocks} Sections)"
        tch_ref = f"**Textbook Reference:** pp. {pp_span}  |  **Major Section:** {major_sec}  |  **Score:** 100/100"

    teacher_parts = [tch_header, tch_ref, ""]
    for cb in compiled_blocks:
        teacher_parts.append(cb["teacher_body_md"])
        teacher_parts.append("")
    teacher_md = sanitize_aesthetics("\n".join(teacher_parts))

    strat_summary = " + ".join(cb["strategy_name"] for cb in compiled_blocks)
    return {
        "student_md": student_md,
        "teacher_md": teacher_md,
        "page_title": f"Sec {codes_label}",
        "page_subtitle": strat_summary,
        "sec_codes": sec_codes,
    }


def _render_front_cover_page(
    chapter_num: int,
    chapter_title: str,
    pages_config: List[Dict[str, Any]],
    cover_mode: str = "central_idea_tracker",
    lang: str = "en",
) -> str:
    """
    Renders the front cover page for modular packets:
      - 'central_idea_tracker': Essential Question + Central Idea Study Guide Tracker table
      - 'score_checklist': Essential Question + Section Score / Stamp Table
      - 'none': Empty string
    Supports both packed multi-section pages and standalone single-section pages.
    """
    if cover_mode == "none":
        return ""

    is_es = (lang == "es")
    ch_std = CHAPTER_STANDARDS_MAP.get(str(chapter_num), CHAPTER_STANDARDS_MAP.get("5", {}))
    eq = ch_std.get("essential_question", "¿Qué acontecimientos históricos marcaron esta época?" if is_es else "What key historical developments shaped this era?")

    seen = set()
    sec_entries = []
    for p in pages_config:
        for blk in get_page_blocks(p):
            sm = blk.get("section_meta", {})
            if is_es:
                sm = get_localized_section_meta(sm, lang="es")
            code = str(sm.get("section_code", ""))
            if code and code not in seen:
                seen.add(code)
                sec_entries.append({
                    "code": code,
                    "title": sm.get("title", ""),
                    "pages": sm.get("printed_pages", ""),
                })

    is_dense_cover = len(sec_entries) > 8
    takeaway_cell = (
        "________________________________________________________________"
        if is_dense_cover else
        "________________________________________________________________<br>________________________________________________________________"
    )

    if is_es:
        cover_lines = [
            f"# Capítulo {chapter_num}: {chapter_title} — Cuaderno de trabajo",
            f"**Pregunta esencial del capítulo:** *{eq}*",
        ]
        if cover_mode == "score_checklist":
            cover_lines.extend([
                "**Instrucciones del cuaderno:** Completa cada actividad de las secciones y registra tus sellos de verificación o calificaciones a continuación.",
                "[CENTER_HEADING: Registro de calificaciones y verificación de secciones]",
                "| Sección # | Título de la sección y páginas | Estado / Fecha | Sello / Calificación |",
                "| :--- | :--- | :---: | :---: |",
            ])
            for s in sec_entries:
                cover_lines.append(
                    f"| **Sec. {s['code']}** | {s['title']} *(págs. {s['pages']})* | [   /   ] | _____ / 100 |"
                )
        else:
            cover_lines.extend([
                "**Registro de ideas centrales de la sección:** A medida que completemos cada sección, escribe tu **conclusión de la idea central en 1 oración** en la tabla. ¡Esta portada te servirá como guía de estudio al final de la unidad!",
                "[CENTER_HEADING: Registro acumulativo de ideas centrales para la guía de estudio]",
                "| Sección y páginas | Idea central en 1 oración (Guía de estudio) | Sello del docente |",
                "| :--- | :--- | :---: |",
            ])
            for s in sec_entries:
                sec_cell = (
                    f"**Sec. {s['code']}:** {s['title']} *(págs. {s['pages']})*"
                    if is_dense_cover else
                    f"**Sec. {s['code']}:** {s['title']}<br>*(págs. {s['pages']})*"
                )
                cover_lines.append(
                    f"| {sec_cell} | {takeaway_cell} | [ SELLO ] |"
                )
    else:
        cover_lines = [
            f"# Chapter {chapter_num}: {chapter_title} — Curriculum Packet",
            f"**Chapter Essential Question:** *{eq}*",
        ]
        if cover_mode == "score_checklist":
            cover_lines.extend([
                "**Packet Instructions:** Complete each section activity in this packet and track your completion stamps or scores below.",
                "[CENTER_HEADING: Chapter Section Completion & Score Tracker]",
                "| Section # | Section Title & Textbook Pages | Status / Completion Date | Teacher Stamp / Score |",
                "| :--- | :--- | :---: | :---: |",
            ])
            for s in sec_entries:
                cover_lines.append(
                    f"| **Sec. {s['code']}** | {s['title']} *(pp. {s['pages']})* | [   /   ] | _____ / 100 |"
                )
        else:
            cover_lines.extend([
                "**Chapter Central Idea Study Guide Tracker:** As we complete each section in this unit, record your **1-sentence Central Idea takeaway** in the table below. This cover page serves as your end-of-unit study guide!",
                "[CENTER_HEADING: Cumulative Central Idea Study Guide Tracker]",
                "| Section & Pages | 1-Sentence Central Idea Takeaway (Study Guide Log) | Teacher Stamp |",
                "| :--- | :--- | :---: |",
            ])
            for s in sec_entries:
                sec_cell = (
                    f"**Sec. {s['code']}:** {s['title']} *(pp. {s['pages']})*"
                    if is_dense_cover else
                    f"**Sec. {s['code']}:** {s['title']}<br>*(pp. {s['pages']})*"
                )
                cover_lines.append(
                    f"| {sec_cell} | {takeaway_cell} | [ STAMP ] |"
                )

    return "\n".join(cover_lines).strip()


def build_custom_modular_packet(
    pages_config: List[Dict[str, Any]],
    include_cover: bool = False,
    cover_mode: str = "central_idea_tracker",
    footer_mode: str = "gb_01_points_stamp",
    packet_title: Optional[str] = None,
    lang: str = "en",
) -> Dict[str, Any]:
    """
    Builds a custom modular student packet and matching teacher answer key page-by-page
    from the Dynamic Page Tray.
    Supports both:
      - Multi-section packed pages (each item has 'blocks': [block1, block2, ...], 'page_mode': 'packed')
      - Standalone single-section pages (1 block or legacy flat dict with 'section_meta')
    Supports English ('en') and authentic Spanish ('es') student handouts.
    """
    from src.preview_renderer import format_booklet_for_web
    from pdf_exporter import compile_both_pdfs, html_to_pdf_bytes, create_pdf_bundle_zip

    all_blocks_flat = [blk for p in (pages_config or []) for blk in get_page_blocks(p)]

    if not pages_config or not all_blocks_flat:
        empty_md = "## Empty Packet\n\nNo pages currently in packet. Add a page to begin."
        empty_html = format_booklet_for_web(empty_md)
        try:
            empty_pdf = html_to_pdf_bytes(empty_html, "Empty Packet")
            empty_zip = create_pdf_bundle_zip({"Student_Packet.pdf": empty_pdf})
        except Exception:
            empty_pdf = b""
            empty_zip = b""
        return {
            "student_packet_md": empty_md,
            "student_packet_html": empty_html,
            "teacher_key_md": empty_md,
            "teacher_key_html": empty_html,
            "student_pages_md": [],
            "teacher_pages_md": [],
            "page_summaries": [],
            "has_cover": False,
            "student_pdf_bytes": empty_pdf,
            "teacher_pdf_bytes": empty_pdf,
            "bundle_zip_bytes": empty_zip,
            "total_pages": 0,
            "base_filename": "Empty_Packet",
            "is_single_section": True,
            "primary_chapter_num": 1,
            "primary_chapter_title": "Curriculum",
            "primary_section_code": "1.1",
            "primary_section_title": "Section",
            "lang": lang,
        }

    first_sec = all_blocks_flat[0]["section_meta"]
    if lang == "es":
        first_sec = get_localized_section_meta(first_sec, lang="es")

    ch_num = first_sec.get("chapter_num", 1)
    ch_title = first_sec.get("chapter_title", f"Chapter {ch_num}")
    sec_code = str(first_sec.get("section_code", "1.1"))
    sec_title = first_sec.get("title", "Section")

    all_ch_nums = sorted(list(set(b["section_meta"].get("chapter_num", ch_num) for b in all_blocks_flat)))
    all_sec_codes = [str(b["section_meta"].get("section_code", "")) for b in all_blocks_flat]
    is_single_sec = len(all_ch_nums) == 1 and len(set(all_sec_codes)) == 1

    lang_suffix = "_ES" if lang == "es" else ""
    if is_single_sec:
        base_filename = f"Chp{ch_num:02d}_Sec{sec_code}_Packet{lang_suffix}"
    elif len(all_ch_nums) == 1:
        clean_sec_range = f"{all_sec_codes[0]}-{all_sec_codes[-1]}" if all_sec_codes else f"Sec{sec_code}"
        base_filename = f"Chp{ch_num:02d}_Sec{clean_sec_range}_Packet{lang_suffix}"
    else:
        base_filename = f"Custom_Chp{all_ch_nums[0]}-Chp{all_ch_nums[-1]}_Packet{lang_suffix}"

    student_pages_md: List[str] = []
    teacher_pages_md: List[str] = []
    page_summaries: List[Dict[str, Any]] = []

    # Optional Cover Page (when printed double-sided, Cover = Page 1 front, so every 2-page spread opens facing!)
    has_cover = bool(include_cover and len(pages_config) >= 2 and cover_mode != "none")
    if has_cover:
        cov_md = _render_front_cover_page(ch_num, ch_title, pages_config, cover_mode, lang=lang)
        if cov_md:
            student_pages_md.append(cov_md)
            teacher_pages_md.append(cov_md)
            page_summaries.append({
                "title": "Cover Page",
                "subtitle": "Packet Cover",
                "is_cover": True,
                "is_scaffolded": False,
                "sec_codes": [],
            })

    # Render each page (packed multi-section or standalone single-section)
    for idx, p_cfg in enumerate(pages_config, 1):
        res = build_packed_page_content(
            page_cfg=p_cfg,
            footer_mode=footer_mode,
            lang=lang,
        )
        p_blocks = get_page_blocks(p_cfg)
        side = p_cfg.get("spread_side", "")
        side_tag = " (Left)" if (p_cfg.get("page_mode") == "packed" and side == "left") else (" (Right)" if (p_cfg.get("page_mode") == "packed" and side == "right") else "")
        student_pages_md.append(res["student_md"])
        teacher_pages_md.append(res["teacher_md"])
        page_summaries.append({
            "title": f"Page {idx}: {res['page_title']}{side_tag}",
            "subtitle": res["page_subtitle"],
            "is_cover": False,
            "is_scaffolded": any(bool(b.get("is_scaffolded", False)) for b in p_blocks),
            "sec_codes": res["sec_codes"],
        })

    full_student_md = "\n\n[PAGE_BREAK]\n\n".join(student_pages_md)
    full_teacher_md = "\n\n[PAGE_BREAK]\n\n".join(teacher_pages_md)

    full_student_html = format_booklet_for_web(full_student_md)
    full_teacher_html = format_booklet_for_web(full_teacher_md)

    try:
        student_pdf, teacher_pdf = compile_both_pdfs(
            full_student_html,
            f"{base_filename} - Student Packet",
            full_teacher_html,
            f"{base_filename} - Teacher Answer Key",
        )
        bundle_zip = create_pdf_bundle_zip({
            f"{base_filename}_Student_Packet.pdf": student_pdf,
            f"{base_filename}_Teacher_Answer_Key.pdf": teacher_pdf,
        })
    except Exception as pdf_err:
        logger.warning(f"Could not compile modular packet PDFs: {pdf_err}")
        student_pdf = b""
        teacher_pdf = b""
        bundle_zip = b""

    return {
        "student_packet_md": full_student_md,
        "student_packet_html": full_student_html,
        "teacher_key_md": full_teacher_md,
        "teacher_key_html": full_teacher_html,
        "student_pages_md": student_pages_md,
        "teacher_pages_md": teacher_pages_md,
        "page_summaries": page_summaries,
        "has_cover": has_cover,
        "student_pdf_bytes": student_pdf,
        "teacher_pdf_bytes": teacher_pdf,
        "bundle_zip_bytes": bundle_zip,
        "total_pages": len(student_pages_md),
        "base_filename": base_filename,
        "is_single_section": is_single_sec,
        "primary_chapter_num": ch_num,
        "primary_chapter_title": ch_title,
        "primary_section_code": sec_code,
        "primary_section_title": sec_title,
        "lang": lang,
    }
