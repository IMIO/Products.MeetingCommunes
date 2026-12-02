# -*- coding: utf-8 -*-
#
# File: testAnnexTemplate.py
#
# GNU General Public License (GPL)
#

from Products.MeetingCommunes.tests.MeetingCommunesTestCase import MeetingCommunesTestCase
from Products.PloneMeeting.tests.testAnnexTemplate import testAnnexTemplate as pmtat


class testAnnexTemplate(MeetingCommunesTestCase, pmtat):
    ''' '''


def test_suite():
    from unittest import TestSuite, makeSuite
    suite = TestSuite()
    suite.addTest(makeSuite(testAnnexTemplate, prefix='test_pm_'))
    return suite
