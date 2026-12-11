# -*- coding: utf-8 -*-
#
# File: testCustomWorkflows.py
#
# GNU General Public License (GPL)
#

from datetime import timedelta
from Products.CMFCore.permissions import AccessContentsInformation
from Products.CMFCore.permissions import View
from Products.MeetingCommunes.tests.MeetingCommunesTestCase import MeetingCommunesTestCase
from Products.PloneMeeting.utils import get_advice_alive_states


class testCustomWorkflows(MeetingCommunesTestCase):
    """Tests the default workflows implemented in MeetingCommunes."""

    def test_FreezeMeeting(self):
        """
           When we freeze a meeting, every presented items will be frozen
           too and their state will be set to 'itemfrozen'.  When the meeting
           come back to 'created', every items will be corrected and set in the
           'presented' state
        """
        # First, define recurring items in the meeting config
        self.changeUser('pmManager')
        # create a meeting
        meeting = self.create('Meeting')
        # create 2 items and present it to the meeting
        item1 = self.create('MeetingItem', title='The first item')
        self.presentItem(item1)
        item2 = self.create('MeetingItem', title='The second item')
        self.presentItem(item2)
        wftool = self.portal.portal_workflow
        # every presented items are in the 'presented' state
        self.assertEqual('presented', wftool.getInfoFor(item1, 'review_state'))
        self.assertEqual('presented', wftool.getInfoFor(item2, 'review_state'))
        # every items must be in the 'itemfrozen' state if we freeze the meeting
        self.freezeMeeting(meeting)
        self.assertEqual('itemfrozen', wftool.getInfoFor(item1, 'review_state'))
        self.assertEqual('itemfrozen', wftool.getInfoFor(item2, 'review_state'))
        # when an item is 'itemfrozen' it will stay itemfrozen if nothing
        # is defined in the meetingConfig.onMeetingTransitionItemActionToExecute
        self.meetingConfig.setOnMeetingTransitionItemActionToExecute([])
        self.backToState(meeting, 'created')
        self.assertEqual('itemfrozen', wftool.getInfoFor(item1, 'review_state'))
        self.assertEqual('itemfrozen', wftool.getInfoFor(item2, 'review_state'))

    def test_CloseMeeting(self):
        """
           When we close a meeting, every items are set to accepted if they are still
           not decided...
        """
        # First, define recurring items in the meeting config
        self.changeUser('pmManager')
        # create a meeting (with 7 items)
        meeting = self.create('Meeting')
        item1 = self.create('MeetingItem')  # id=o2
        item1.setProposingGroup(self.vendors_uid)
        item1.setAssociatedGroups((self.developers_uid,))
        item2 = self.create('MeetingItem')  # id=o3
        item2.setProposingGroup(self.developers_uid)
        item3 = self.create('MeetingItem')  # id=o4
        item3.setProposingGroup(self.vendors_uid)
        item4 = self.create('MeetingItem')  # id=o5
        item4.setProposingGroup(self.developers_uid)
        item5 = self.create('MeetingItem')  # id=o7
        item5.setProposingGroup(self.vendors_uid)
        item6 = self.create('MeetingItem', title='The sixth item')
        item6.setProposingGroup(self.vendors_uid)
        item7 = self.create('MeetingItem')  # id=o8
        item7.setProposingGroup(self.vendors_uid)
        for item in (item1, item2, item3, item4, item5, item6, item7):
            self.presentItem(item)
        # we freeze the meeting
        self.freezeMeeting(meeting)
        # a MeetingManager can put the item back to presented
        self.backToState(item7, 'presented')
        # we decide the meeting
        # while deciding the meeting, every items that where presented are frozen
        self.decideMeeting(meeting)
        # change all items in all different state (except first who is in good state)
        self.backToState(item7, 'presented')
        self.do(item2, 'delay')
        if 'pre_accept' in self.transitions(item3):
            self.do(item3, 'pre_accept')
        self.do(item4, 'accept_but_modify')
        self.do(item5, 'refuse')
        self.do(item6, 'accept')
        # we close the meeting
        self.do(meeting, 'close')
        # every items must be in the 'decided' state if we close the meeting
        wftool = self.portal.portal_workflow
        # itemfrozen change into accepted
        self.assertEqual('accepted', wftool.getInfoFor(item1, 'review_state'))
        # delayed stays delayed (it's already a 'decide' state)
        self.assertEqual('delayed', wftool.getInfoFor(item2, 'review_state'))
        # pre_accepted change into accepted or item was accepted automatically from itemFrozen
        self.assertEqual('accepted', wftool.getInfoFor(item3, 'review_state'))
        # accepted_but_modified stays accepted_but_modified (it's already a 'decide' state)
        self.assertEqual('accepted_but_modified', wftool.getInfoFor(item4, 'review_state'))
        # refused stays refused (it's already a 'decide' state)
        self.assertEqual('refused', wftool.getInfoFor(item5, 'review_state'))
        # accepted stays accepted (it's already a 'decide' state)
        self.assertEqual('accepted', wftool.getInfoFor(item6, 'review_state'))
        # presented change into accepted
        self.assertEqual('accepted', wftool.getInfoFor(item7, 'review_state'))

    def test_pm_ObserversMayViewInEveryStates(self):
        """A MeetingObserverLocal has every 'View' permissions in every states."""
        def _checkObserverMayView(item):
            """Log as 'pmObserver1' and check if he has every 'View' like permissions."""
            original_user_id = self.member.getId()
            self.changeUser('pmObserver1')
            # compute permissions to check, it is View + ACI + every "PloneMeeting: Read ..." permissions
            itemWF = self.portal.portal_workflow.getWorkflowsFor(item)[0]
            read_permissions = [permission for permission in itemWF.permissions
                                if permission.startswith('PloneMeeting: Read')]
            read_permissions.append(View)
            read_permissions.append(AccessContentsInformation)
            for read_permission in read_permissions:
                self.assertTrue(self.hasPermission(read_permission, item))
            self.changeUser(original_user_id)
        # enable prevalidation
        cfg = self.meetingConfig
        self.changeUser('pmManager')
        self._enablePrevalidation(cfg)
        self._turnUserIntoPrereviewer(self.member)
        item = self.create('MeetingItem')
        item.setDecision(self.decisionText)
        meeting = self.create('Meeting')
        for transition in self.TRANSITIONS_FOR_PRESENTING_ITEM_1:
            _checkObserverMayView(item)
            if transition in self.transitions(item):
                self.do(item, transition)
        _checkObserverMayView(item)
        for transition in self.TRANSITIONS_FOR_CLOSING_MEETING_1:
            _checkObserverMayView(item)
            if transition in self.transitions(meeting):
                self.do(meeting, transition)
        _checkObserverMayView(item)
        # we check that item and meeting did their complete workflow
        self.assertEqual(item.query_state(), 'accepted')
        self.assertEqual(meeting.query_state(), 'closed')

    def test_pm_AdviceCustomWorkflowDelayAwareCorrectlyUpdated(self):
        """When an delay aware advice using a custom workflow is in a custom review_state,
           it is correctly updated by the night task."""
        self._configureFinancesAdvice()
        cfg = self.meetingConfig
        cfg.setItemAdviceStates((self._stateMappingFor('itemcreated'), ))
        cfg.setItemAdviceEditStates((self._stateMappingFor('itemcreated'), ))
        cfg.setItemAdviceViewStates((self._stateMappingFor('itemcreated'), ))
        cfg.setCustomAdvisers((
            {'row_id': 'unique_id_001',
             'org': self.vendors_uid,
             'for_item_created_from': '2024/01/01',
             'delay': '10',
             'delay_left_alert': '4',
             'delay_label': 'Finance advice',
             'is_linked_to_previous_row': '0'}, ))
        # create item and ask 2 advices
        self.changeUser('pmCreator1')
        item = self.create('MeetingItem',
                           title="Item to advice",
                           category='development',
                           optionalAdvisers=('%s__rowid__unique_id_001' % self.vendors_uid, ))
        self.changeUser('pmReviewer2')
        vendors_advice_portal_type = self.tool._advicePortalTypeForAdviser(self.vendors_uid)
        cfg.setDefaultAdviceHiddenDuringRedaction([vendors_advice_portal_type])
        vendors_advice = self.add_advice(
            item,
            **{'advice_group': self.vendors_uid,
               'advice_type': u'positive_with_remarks',
               'advice_comment': u'My comment',
               'advice_portal_type': vendors_advice_portal_type})
        # is delay aware
        self.assertEqual(item.adviceIndex[self.vendors_uid]['delay'], '10')
        # is in a custom review_state
        self.assertEqual(vendors_advice.query_state(), 'proposed_to_financial_manager')
        # is returned taken into account by @@update-delay-aware-advices query
        self.changeUser('siteadmin')
        query = self.portal.restrictedTraverse('@@update-delay-aware-advices')._computeQuery()
        self.assertTrue(item.UID() in [brain.UID for brain in self.catalog(**query)])
        # every not ended states are taken into account
        self.assertEqual(
            sorted(get_advice_alive_states()),
            ['advice_under_edit', 'financial_advice_signed', 'proposed_to_financial_manager'])
        # check that @@pm-night-tasks does the job
        # avoid failing test due to delay computation
        self.tool.setHolidays([])
        self.tool.setDelayUnavailableEndDays([])
        self.tool.setWorkingDays(('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun', ))
        self.tool.notifyModified()
        # for now 10 days left
        self.assertEqual(item.adviceIndex[self.vendors_uid]['delay_infos']['left_delay'], 10)
        item.adviceIndex[self.vendors_uid]['delay_started_on'] = \
                item.adviceIndex[self.vendors_uid]['delay_started_on'] - timedelta(1)
        # after update by @@pm-night-tasks, 9 days left
        self.portal.restrictedTraverse('@@pm-night-tasks')()
        self.assertEqual(item.adviceIndex[self.vendors_uid]['delay_infos']['left_delay'], 9)

    def test_pm_Show_advice_on_final_wf_transition_when_item_in_advice_not_giveable_state(self):
        """Test especially that if a finances advice is taken back in a state
           where it is no more giveable, it is not shown if advice WF was not ended."""
        self._configureFinancesAdvice()
        cfg = self.meetingConfig
        cfg.setItemAdviceStates((self._stateMappingFor('itemcreated'), ))
        cfg.setItemAdviceEditStates((self._stateMappingFor('itemcreated'), ))
        cfg.setItemAdviceViewStates((self._stateMappingFor('itemcreated'), ))
        # create item and ask advice
        self.changeUser('pmCreator1')
        item = self.create('MeetingItem',
                           title="Item to advice",
                           category='development',
                           optionalAdvisers=(self.vendors_uid, ))
        self.changeUser('pmReviewer2')
        vendors_advice_portal_type = self.tool._advicePortalTypeForAdviser(self.vendors_uid)
        cfg.setDefaultAdviceHiddenDuringRedaction([vendors_advice_portal_type])
        vendors_advice = self.add_advice(
            item,
            **{'advice_group': self.vendors_uid,
               'advice_type': u'positive_with_remarks',
               'advice_comment': u'My comment',
               'advice_portal_type': vendors_advice_portal_type})
        self.assertEqual(vendors_advice.query_state(), 'proposed_to_financial_manager')
        self.assertTrue(vendors_advice.advice_hide_during_redaction)
        # propose item, it will still be hidden during redaction
        self.proposeItem(item)
        self.assertEqual(vendors_advice.query_state(), 'advice_given')
        self.assertTrue(vendors_advice.advice_hide_during_redaction)
        self.assertTrue(item.adviceIndex[self.vendors_uid]['hidden_during_redaction'])

    def test_pm_Show_advice_on_final_wf_transition_when_item_leaves_waiting_advices(self):
        """Test ToolPloneMeeting.advisersConfig 'show_advice_on_final_wf_transition'
           when the finances advice is hidden by default and only given while the item
           is waiting advices.  The advice is hidden again when going back from it's final
           WF state.  When the item leaves the waiting advices state, the advice is given
           by the application ('advice_given'), it is not hidden again if it was shown
           when it reached it's final WF state."""
        # ease override by subproducts
        if not self._check_wfa_available(['add_advicecreated_state'], related_to="MeetingAdvice") or \
           not self._check_wfa_available(['waiting_advices',
                                          'waiting_advices_from_last_val_level',
                                          'waiting_advices_adviser_send_back',
                                          'waiting_advices_adviser_may_validate']):
            return

        self._configureFinancesAdvice(enable_add_advicecreated=True)
        cfg = self.meetingConfig
        self._enablePrevalidation(cfg)
        self._activate_wfas(('waiting_advices',
                             'waiting_advices_from_last_val_level',
                             'waiting_advices_adviser_send_back',
                             'waiting_advices_adviser_may_validate'))
        # get the waiting advices state id from the item WF as it depends on the validation levels
        item_wf = self.wfTool.getWorkflowsFor(cfg.getItemTypeName())[0]
        waiting_advices_state = item_wf.transitions['wait_advices_from_prevalidated'].new_state_id
        cfg.setItemAdviceStates((waiting_advices_state, ))
        cfg.setItemAdviceEditStates((waiting_advices_state, ))
        cfg.setItemAdviceViewStates((waiting_advices_state, ))
        cfg.setDefaultAdviceHiddenDuringRedaction(('meetingadvicefinances', ))
        # finances advice automatically asked with a delay
        cfg.setCustomAdvisers(
            [{'row_id': 'unique_id_123',
              'org': self.vendors_uid,
              'gives_auto_advice_on': 'python: True',
              'for_item_created_from': '2016/08/08',
              'delay': '10',
              'delay_label': ''}, ])

        def _create_item_waiting_advices_with_advice():
            self.changeUser('pmCreator1')
            item = self.create('MeetingItem')
            self.assertEqual(item.adviceIndex.keys(), [self.vendors_uid])
            self.prevalidateItem(item)
            self.changeUser('pmReviewer1')
            self.do(item, 'wait_advices_from_prevalidated')
            # advice is hidden by default
            self.changeUser('pmReviewer2')
            advice = self.add_advice(
                item, advice_type=u'negative', advice_portal_type='meetingadvicefinances')
            self.assertEqual(advice.query_state(), 'advicecreated')
            self.assertTrue(advice.advice_hide_during_redaction)
            self.assertTrue(item.adviceIndex[self.vendors_uid]['hidden_during_redaction'])
            return item, advice

        # sent back by adviser before the advice is signed, the advice is
        # given by the application but it did not reach it's final WF state, it stays hidden
        item, advice = _create_item_waiting_advices_with_advice()
        self.do(item, 'backTo_prevalidated_from_waiting_advices')
        self.assertEqual(advice.query_state(), 'advice_given')
        self.assertTrue(advice.advice_hide_during_redaction)
        self.assertTrue(item.adviceIndex[self.vendors_uid]['hidden_during_redaction'])

        # signed advice is shown
        item, advice = _create_item_waiting_advices_with_advice()
        self.do(advice, 'proposeToFinancialManager')
        self.assertTrue(advice.advice_hide_during_redaction)
        self.assertTrue(item.adviceIndex[self.vendors_uid]['hidden_during_redaction'])
        self.do(advice, 'signFinancialAdvice')
        self.assertFalse(advice.advice_hide_during_redaction)
        self.assertFalse(item.adviceIndex[self.vendors_uid]['hidden_during_redaction'])
        # going back from the final WF state, the advice is hidden again
        self.do(advice, 'backToProposedToFinancialManager')
        self.assertTrue(advice.advice_hide_during_redaction)
        self.assertTrue(item.adviceIndex[self.vendors_uid]['hidden_during_redaction'])
        self.do(advice, 'signFinancialAdvice')
        self.assertFalse(advice.advice_hide_during_redaction)
        self.assertFalse(item.adviceIndex[self.vendors_uid]['hidden_during_redaction'])
        # validated by adviser, the advice is given by the application and is not hidden again
        self.do(item, 'backTo_validated_from_waiting_advices')
        self.assertEqual(item.query_state(), 'validated')
        self.assertEqual(advice.query_state(), 'advice_given')
        self.assertFalse(advice.advice_hide_during_redaction)
        self.assertFalse(item.adviceIndex[self.vendors_uid]['hidden_during_redaction'])
