# Test quality rules

These rules are common to every language. Every language agent, `/flow:plan-it` and `/flow:execute` use them to plan tests and to write them. Every rule is mandatory.

## Rules

1. **Table-driven.** Write every test as a table of cases, in the form the language supports.
   - Go: a slice of case structs run with `t.Run`.
   - Python: `pytest.mark.parametrize`.
   - TypeScript and JavaScript: `it.each` or `test.each`.
   - Java: `@ParameterizedTest` with `@MethodSource`, or the project's own table form, such as JUnit dynamic tests.
   - C#: `[Theory]` with `[MemberData]`.
   - Any other language: a list of cases run by one loop or the framework's own table feature.
2. **A comment on every test.** Each test, and each case in a table, carries a comment that says exactly what it tests and what it expects. A test without that comment has no intent and is not finished.
3. **Behaviour, not text.** Assert the input and output of the unit, or its observable effect. Never lock in specific lines of code, words in a source file, the text of a log line or the number of internal calls, unless that text or call is the behaviour itself. Never read a source file in a test to check what it contains.
4. **Corner cases.** For each function, list and cover: empty, nil or None, zero, one, many, boundary and maximum values, duplicates, invalid input, and an error from each dependency. Add timeout, cancellation and concurrency where the function has them.
5. **Real mocking.** Mock only the boundaries of the unit. Set exact expectations: the arguments, the return and the call that must happen. Never use an "anything" matcher to make a test pass. An "anything" matcher is allowed only for an argument the case does not care about, or where the project's own rule requires it, and the case comment says why.
6. **Mocks return what the real dependency returns.** For a failure case, return the error type the real dependency returns.
7. **Failure messages.** Every assertion carries a message that says what was expected and why.
8. **Planning.** A plan lists, for each function under test, the table rows: name, setup, input and expected result. It lists the corner cases from rule 4 that apply.
9. **Implementing.** Write the table first. Each new test fails for the right reason before the code that makes it pass.
10. **One branch per case.** Each case covers a branch or scenario that no other case covers. Cover every corner case from rule 4. Never remove a case to save lines.
    - Verify: list the cases of each table. Each names a distinct branch or scenario.
