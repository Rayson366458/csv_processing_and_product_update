====================================================================
  MONTHLY REPORT PIPELINE - HOW TO RUN A MONTH
====================================================================

  This is the short version. It assumes you have opened a command
  window before, but nothing more than that.

  If anything goes wrong that is not listed here, STOP and contact
  the person who set this up. Nothing you can do by clicking will
  break the record files - the only step that changes them is the
  very last one, and you run that yourself, on purpose.

--------------------------------------------------------------------
  WHAT THIS DOES
--------------------------------------------------------------------

  Seven record files hold one row per past trade. Each month the
  broker sends a file of new trades with some cells left blank.
  This pipeline fills those blanks in and hands you seven finished
  files to check.

  It costs about USD 20 of Claude usage per month and takes one to
  two hours, most of which needs nobody watching.

--------------------------------------------------------------------
  DOING A MONTH - FOUR STEPS
--------------------------------------------------------------------

  STEP 1.  Put the broker file in the inbox

     Copy the broker's file into the folder called

         inbox

     It must be the ONLY file in there. If last month's file is
     still sitting in it, delete that one first.

     You do not have to rename it or tell the program which month
     it is. The month is read out of the file's own name.


  STEP 2.  Double-click  RUN_MONTH_AUTO.bat

     A black window opens and works through the whole month without
     stopping. Leave it running. It is normal for a line to sit
     unchanged for several minutes - a "... 3m elapsed" line every
     minute means it is working, not stuck.

     If you would rather it paused at each step and showed you the
     numbers, double-click RUN_MONTH.bat instead and choose 2.


  STEP 3.  Check the seven finished files

     When it finishes it prints a folder path ending in _OUTPUT.
     Open that folder. Seven files. Open them and look at them.

     Nothing has been changed permanently yet. If they are wrong,
     you can stop here and nothing is lost.


  STEP 4.  Accept them

     The window printed one command at the end, on its own line,
     starting with a quotation mark and ending in the word
     "promote" and a month.

     Select that whole line, copy it, paste it into the same window
     (right-click pastes), and press Enter.

     THAT is the step that updates the record files. It backs up
     the old ones first. Until you run it, nothing has changed.

--------------------------------------------------------------------
  IF IT STOPS
--------------------------------------------------------------------

  Read the message. Every stop in this system says what stopped it,
  and nothing is damaged by stopping.

  Then try ONE thing: double-click the same file again.

  It picks up where it stopped. It does not start over, and it does
  not pay twice for work that was already done. A stop caused by
  running out of Claude usage for the day is fixed by waiting a few
  hours and double-clicking again.

  If the second attempt stops in the same place, STOP and contact
  the person who set this up. Send them:

     - a photo or copy of the black window
     - the file  runs\<the month>\logs\run.log

  Do not try to fix files by hand. Do not delete anything.

--------------------------------------------------------------------
  THE SIX RULES
--------------------------------------------------------------------

  1. Exactly one broker file in inbox, never two.
  2. Never edit anything in the folder called masters by hand.
  3. Never edit the finished files in _OUTPUT. If something is
     wrong there, contact the person who set this up.
  4. Never delete a folder under runs until you are happy with
     that month's finished files. It is the only copy that can
     fix a mistake.
  5. Only one machine runs a month at a time.
  6. If it stops, read what it says before doing anything.

--------------------------------------------------------------------
  ONE-TIME SETUP ON A NEW MACHINE
--------------------------------------------------------------------

  You should not need to do this - but if you are told to:

     1. Copy the ZIP you were given onto this machine.
     2. RIGHT-CLICK the ZIP, choose Properties, tick Unblock,
        click OK. Do this BEFORE extracting. It matters.
     3. Extract it somewhere ordinary, like your Desktop.
     4. Double-click  START_HERE.bat  inside it.
     5. It asks three things: where to install (paste the path you
        were given), a Claude login in your browser, and permission
        for one test that costs a few cents. Say yes to the test.

  Then double-click CHECK_CLAUDE.bat in the installed folder once.

  Anything unexpected during setup: stop and ask. Setup is the part
  where guessing costs the most time.

--------------------------------------------------------------------
  MORE DETAIL

  docs\POWER_USER_GUIDE.md    if you want to fix small things
                              yourself before calling for help
====================================================================
